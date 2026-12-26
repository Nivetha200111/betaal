/// Where Betaal lives. For testing against another copy: `--dart-define=SITE=http://localhost:8123`.
const site = String.fromEnvironment('SITE', defaultValue: 'https://betaal-production.up.railway.app');
final home = Uri.parse('$site/');

/// Only Betaal's own pages open inside the app, and only they get the microphone.
bool isOurs(Uri? uri) =>
    uri != null && uri.scheme == home.scheme && uri.host == home.host && uri.port == home.port;

final _link = RegExp(r'https?://[^\s<>"“”]+', caseSensitive: false);
final _tail = RegExp(r'''[.,;:!?)\]}'’]+$''');

/// A shared passage this long is what the reader wants to read, even with a link at the end.
const _passage = 40;

/// Far more than Betaal reads in one go, and short enough for an address.
const _longest = 20000;

/// What to open for something shared from another app, or null if there's nothing to read.
///
/// It goes after the `#`, so what people read never reaches the server's logs.
Uri? addressFor(String shared) {
  final text = shared.trim();
  if (text.isEmpty) return null;
  final link = _link.firstMatch(text)?[0]?.replaceFirst(_tail, '');
  final words = text.replaceAll(_link, ' ').trim();
  final uri = link == null ? null : Uri.tryParse(link);
  if (uri != null && uri.host.isNotEmpty && words.split(RegExp(r'\s+')).length < _passage) {
    if (isOurs(uri)) return uri; // An invitation to a club.
    return Uri.parse('$site/#link=${Uri.encodeComponent(link!)}');
  }
  final passage = String.fromCharCodes((words.isEmpty ? text : words).runes.take(_longest));
  return Uri.parse('$site/#text=${Uri.encodeComponent(passage)}');
}
