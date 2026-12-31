import 'dart:async';
import 'dart:convert';

import 'package:http/http.dart' as http;

/// Base URL of the shop CRM API. Override at build time with
/// `--dart-define=CRM_API_URL=https://staging.example.com/api/crm/v1`.
const crmApiUrl = String.fromEnvironment(
  'CRM_API_URL',
  defaultValue: 'https://adminpapa.papabear4u.com/api/crm/v1',
);

/// A failed call. [message] is safe to show in a toast.
class ApiException implements Exception {
  const ApiException(this.status, this.message, [this.errors = const {}]);

  final int status;
  final String message;
  final Map<String, List<String>> errors;

  bool get unauthorized => status == 401;

  /// First field error if there is one, else the message.
  String get display {
    for (final list in errors.values) {
      if (list.isNotEmpty) return list.first;
    }
    return message;
  }

  @override
  String toString() => 'ApiException($status, $message)';
}

/// Thin JSON client for `/api/crm/v1`. Every answer is
/// `{success, status, message, data}`; this returns `data` or throws [ApiException].
class ApiClient {
  ApiClient({http.Client? client, this.baseUrl = crmApiUrl}) : _http = client ?? http.Client();

  final http.Client _http;
  final String baseUrl;
  String? token;

  /// Called when the server ends the login (401), so the app can sign out.
  void Function()? onUnauthorized;

  static const _timeout = Duration(seconds: 30);

  Uri _uri(String path, [Map<String, Object?>? query]) {
    final clean = <String, String>{};
    query?.forEach((key, value) {
      if (value != null && '$value'.isNotEmpty) clean[key] = '$value';
    });
    return Uri.parse('$baseUrl$path').replace(queryParameters: clean.isEmpty ? null : clean);
  }

  Map<String, String> get _headers => {
    'Accept': 'application/json',
    'Content-Type': 'application/json',
    if (token != null) 'Authorization': 'Bearer $token',
  };

  Future<dynamic> get(String path, [Map<String, Object?>? query]) =>
      _send(() => _http.get(_uri(path, query), headers: _headers));

  Future<dynamic> post(String path, [Map<String, Object?>? body]) =>
      _send(() => _http.post(_uri(path), headers: _headers, body: jsonEncode(body ?? const {})));

  Future<dynamic> put(String path, [Map<String, Object?>? body]) =>
      _send(() => _http.put(_uri(path), headers: _headers, body: jsonEncode(body ?? const {})));

  Future<dynamic> delete(String path) => _send(() => _http.delete(_uri(path), headers: _headers));

  /// Reads every page of a paged list (up to [maxPages] x 200 rows).
  Future<List<Map<String, dynamic>>> all(String path, [Map<String, Object?>? query, int maxPages = 10]) async {
    final rows = <Map<String, dynamic>>[];
    for (var page = 1; page <= maxPages; page++) {
      final data = await get(path, {...?query, 'per_page': 200, 'page': page});
      if (data is List) return data.cast<Map<String, dynamic>>();
      final map = data as Map<String, dynamic>;
      rows.addAll((map['data'] as List? ?? const []).cast<Map<String, dynamic>>());
      final last = (map['last_page'] as num?)?.toInt() ?? 1;
      if (page >= last) break;
    }
    return rows;
  }

  Future<dynamic> _send(Future<http.Response> Function() call) async {
    http.Response response;
    try {
      response = await call().timeout(_timeout);
    } on TimeoutException {
      throw const ApiException(0, 'The server took too long. Check the connection and try again.');
    } catch (_) {
      throw const ApiException(0, 'No connection to the server. Check the internet and try again.');
    }
    Map<String, dynamic>? body;
    try {
      final decoded = jsonDecode(utf8.decode(response.bodyBytes));
      if (decoded is Map<String, dynamic>) body = decoded;
    } catch (_) {
      body = null;
    }
    final ok = response.statusCode >= 200 && response.statusCode < 300 && (body?['success'] ?? true) == true;
    if (ok) return body?['data'];

    final status = response.statusCode;
    final errors = <String, List<String>>{};
    final raw = body?['errors'];
    if (raw is Map) {
      raw.forEach((key, value) {
        errors['$key'] = value is List ? value.map((e) => '$e').toList() : ['$value'];
      });
    }
    final message = (body?['message'] as String?) ??
        switch (status) {
          401 => 'Please sign in again.',
          403 => 'This login is not allowed to do that.',
          404 => 'That record was not found.',
          429 => 'Too many tries. Wait a minute and try again.',
          _ => 'Something went wrong on the server ($status).',
        };
    if (status == 401) onUnauthorized?.call();
    throw ApiException(status, message, errors);
  }
}

// ---------------------------------------------------------------------------
// Value helpers. The API sends numbers, India-time ISO strings and int ids.

double numOf(Object? value) => value is num ? value.toDouble() : double.tryParse('${value ?? ''}') ?? 0;

int intOf(Object? value) => value is num ? value.toInt() : int.tryParse('${value ?? ''}') ?? 0;

String idOf(Object? value) => value == null ? '' : '$value';

/// Ids are kept as text in the app; the API wants integers.
Object apiId(String id) => int.tryParse(id) ?? id;

const _ist = Duration(hours: 5, minutes: 30);

/// Server time as a plain shop-clock (India) DateTime, whatever the device zone.
DateTime? shopTime(Object? value) {
  if (value == null || '$value'.isEmpty) return null;
  final text = '$value';
  final parsed = DateTime.tryParse(text);
  if (parsed == null) return null;
  final hasZone = text.endsWith('Z') || RegExp(r'[+-]\d\d:?\d\d$').hasMatch(text);
  if (!hasZone) return parsed; // a plain date or local time is already shop time
  final india = parsed.toUtc().add(_ist);
  return DateTime(india.year, india.month, india.day, india.hour, india.minute, india.second);
}

/// "09:30" on [day] as a shop-clock DateTime.
DateTime? timeOn(DateTime day, Object? hhmm) {
  if (hhmm == null) return null;
  final parts = '$hhmm'.split(':');
  if (parts.length < 2) return null;
  return DateTime(day.year, day.month, day.day, int.tryParse(parts[0]) ?? 0, int.tryParse(parts[1]) ?? 0);
}

String two(int n) => n.toString().padLeft(2, '0');

String apiDate(DateTime d) => '${d.year}-${two(d.month)}-${two(d.day)}';

String apiMonth(DateTime d) => '${d.year}-${two(d.month)}';

String apiDateTime(DateTime d) => '${apiDate(d)}T${two(d.hour)}:${two(d.minute)}:00+05:30';
