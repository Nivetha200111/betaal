import 'package:betaal/site.dart';
import 'package:flutter_test/flutter_test.dart';

/// Reads an address the way the web page does.
(String, String) read(Uri? uri) {
  expect(uri.toString(), startsWith('$site/#'));
  final hash = uri.toString().split('#').last;
  final cut = hash.indexOf('=');
  return (hash.substring(0, cut), Uri.decodeComponent(hash.substring(cut + 1)));
}

void main() {
  test('a shared link opens as a link', () {
    const link = 'https://example.com/a%20story?x=1&y=2#part';
    expect(read(addressFor(link)), ('link', link));
    expect(read(addressFor('  A good read\n$link ')), ('link', link));
  });

  test('punctuation after a link is not part of it', () {
    expect(read(addressFor('Read this (https://example.com/story).')), ('link', 'https://example.com/story'));
  });

  test('plain text opens as text, in any language', () {
    for (final text in [
      'Mother Wolf & 100% of her cubs #4',
      'அம்மா ஓநாய் "விழித்தது"',
      'நான் read பண்ணேன் 🐺',
    ]) {
      expect(read(addressFor(text)), ('text', text));
    }
  });

  test('a long passage stays a passage, without the link a reading app adds', () {
    final passage = List.filled(60, 'word').join(' ');
    expect(read(addressFor('$passage\n\nhttps://a.co/abc123')), ('text', passage));
  });

  test('very long text is cut without breaking a letter', () {
    final (kind, text) = read(addressFor('🐺' * 30000));
    expect(kind, 'text');
    expect(text.runes.length, 20000);
  });

  test('nothing to read opens nothing', () => expect(addressFor(' \n '), isNull));

  test('an invitation to a club opens as itself', () {
    expect(addressFor('Join my Betaal club\n$site/?club=AB12').toString(), '$site/?club=AB12');
  });

  test('only our own pages count as ours', () {
    expect(isOurs(Uri.parse('$site/#text=hi')), isTrue);
    for (final other in [
      'http://betaal-production.up.railway.app/',
      'https://betaal-production.up.railway.app.evil.com/',
      'https://betaal-production.up.railway.app:8443/',
      'https://betaal-production.up.railway.app@evil.com/',
      'about:blank',
      'file:///etc/hosts',
    ]) {
      expect(isOurs(Uri.parse(other)), isFalse, reason: other);
    }
  });
}
