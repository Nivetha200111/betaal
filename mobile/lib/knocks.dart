/// Betaal's daily knock: when it comes, and what he says.
library;

/// Betaal stops knocking after two weeks without a visit. Opening the app starts the count again.
const mostKnocks = 14;

const _aboutTheBook = [
  'And then? What happened next in “{book}”?!',
  'I got bored and made up the rest of “{book}”. There’s a camel now. Come and stop me.',
  'King Vikram asked how “{book}” ends. I said everyone turns into soup. Was I close?',
  'One page of “{book}”, then I’ll hang quietly. Promise.',
  'I left “{book}” open at your page. What happens next?',
  'Tell me a bit of “{book}”. The bats up here are terrible company.',
];

const _aboutAnything = [
  'My head’s empty. Read a bit, then tell me a story!',
  'It’s quiet up this banyan tree. What are you reading?',
  'One page is plenty. What happened in it?',
  'King Vikram won’t say a word. You tell me something.',
  'Read me a line of anything. Even the back of a biscuit packet.',
  'I know a wonderful story. It’s wrong, but it’s wonderful. Got a better one?',
];

const _goodbye = 'I’ll stop knocking now. Your place is safe with me, whenever you want it.';

const _numbers = [
  'two', 'three', 'four', 'five', 'six', 'seven', 'eight', //
  'nine', 'ten', 'eleven', 'twelve', 'thirteen', 'fourteen',
];

class Knock {
  const Knock(this.at, this.says);
  final DateTime at;
  final String says;
}

/// The next two weeks of knocks, as if the reader doesn't come back until then.
///
/// [book] must be the one they're reading now, or null. [toldToday] skips today, because they've already been.
List<Knock> knocks({
  required DateTime now,
  required int hour,
  required int minute,
  String? book,
  bool toldToday = false,
}) {
  final passed = !DateTime(now.year, now.month, now.day, hour, minute).isAfter(now);
  final first = passed || toldToday ? 1 : 0;
  return [
    for (var i = 0; i < mostKnocks; i++)
      Knock(
        DateTime(now.year, now.month, now.day + first + i, hour, minute),
        i == mostKnocks - 1 ? _goodbye : _line(now: now, away: first + i, book: book),
      ),
  ];
}

String _line({required DateTime now, required int away, String? book}) {
  // Counting whole days keeps the lines moving on, even when the plan is made again every day.
  final day =
      DateTime.utc(now.year, now.month, now.day + away).millisecondsSinceEpoch ~/ Duration.millisecondsPerDay;
  if (book == null || book.isEmpty) {
    return _aboutAnything[day % _aboutAnything.length];
  }
  if (away >= 2 && away.isEven) {
    return 'Nobody in “$book” has moved for ${_numbers[away - 2]} days. What happened next?';
  }
  return _aboutTheBook[day % _aboutTheBook.length].replaceAll('{book}', book);
}
