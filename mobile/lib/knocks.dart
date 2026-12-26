/// Betaal's daily knock: when it comes, and what he says.
library;

/// Betaal stops knocking after two weeks without a visit. Opening the app starts the count again.
const mostKnocks = 14;

/// Days without a page before he flies home. The same as PATIENCE in app/static/app.js.
const _patience = 3;

/// While he rides on the king's back. The reader is the king.
const _onTheRoad = (
  book: [
    'And then? What happened next in “{book}”?!',
    'It’s a long road, O king. One page of “{book}” and we’re a step closer.',
    'I got bored and made up the rest of “{book}”. There’s a camel now. Come and stop me.',
    'You’ve gone very quiet, O king. What happened next in “{book}”?',
    'I can see the fire from up here. Quick, what happened next in “{book}”?',
  ],
  anything: [
    'It’s a long road, O king. What are you reading?',
    'My head’s empty. Read a bit, then tell me a story!',
    'One page is plenty. What happened in it?',
    'I know a wonderful story. It’s wrong, but it’s wonderful. Got a better one?',
  ],
);

/// While he hangs from his tree.
const _upTheTree = (
  book: [
    'And then? What happened next in “{book}”?!',
    'I got bored and made up the rest of “{book}”. There’s a camel now. Come and stop me.',
    'King Vikram asked how “{book}” ends. I said everyone turns into soup. Was I close?',
    'One page of “{book}”, then I’ll hang quietly. Promise.',
    'I left “{book}” open at your page. What happens next?',
    'Tell me a bit of “{book}”. The bats up here are terrible company.',
  ],
  anything: [
    'My head’s empty. Read a bit, then tell me a story!',
    'It’s quiet up this banyan tree. What are you reading?',
    'One page is plenty. What happened in it?',
    'King Vikram won’t say a word. You tell me something.',
    'Read me a line of anything. Even the back of a biscuit packet.',
    'I know a wonderful story. It’s wrong, but it’s wonderful. Got a better one?',
  ],
);

const _lastChance = (
  book: 'One page of “{book}”, or I’m flying back to my tree.',
  anything: 'One page, or I’m flying back to my tree.',
);

const _flownHome = (
  book: 'I got bored and flew home. One page of “{book}” fetches me back.',
  anything: 'I got bored and flew home. One page fetches me back.',
);

const _goodbye = 'I’ll stop knocking now. Your place is safe with me, whenever you want it.';

const _numbers = [
  'two', 'three', 'four', 'five', 'six', 'seven', 'eight', //
  'nine', 'ten', 'eleven', 'twelve', 'thirteen', 'fourteen',
];

/// Where the reader is on the night road.
class Road {
  const Road({required this.last, required this.riding});

  /// The day they last told him something.
  final DateTime last;

  /// Whether he was on the king's back then. If not, he's already up his tree.
  final bool riding;
}

class Knock {
  const Knock(this.at, this.says);
  final DateTime at;
  final String says;
}

/// The next two weeks of knocks, as if the reader doesn't come back until then.
///
/// [book] must be the one they're reading now, or null. [road] is null until they have set out. [toldToday] skips today, because they've already been.
List<Knock> knocks({
  required DateTime now,
  required int hour,
  required int minute,
  String? book,
  Road? road,
  bool toldToday = false,
}) {
  final passed = !DateTime(now.year, now.month, now.day, hour, minute).isAfter(now);
  final first = passed || toldToday ? 1 : 0;
  return [
    for (var i = 0; i < mostKnocks; i++)
      Knock(
        DateTime(now.year, now.month, now.day + first + i, hour, minute),
        i == mostKnocks - 1 ? _goodbye : _line(now: now, away: first + i, book: book, road: road),
      ),
  ];
}

String _line({required DateTime now, required int away, String? book, Road? road}) {
  // Counting whole days keeps the lines moving on, even when the plan is made again every day.
  final day = _dayNumber(now) + away;
  final quiet = road == null ? away : day - _dayNumber(road.last);
  final riding = road != null && road.riding;
  final named = book != null && book.isNotEmpty;
  String pick(({List<String> book, List<String> anything}) lines) {
    final list = named ? lines.book : lines.anything;
    return list[day % list.length];
  }

  final String line;
  if (riding && quiet == _patience - 1) {
    line = named ? _lastChance.book : _lastChance.anything;
  } else if (riding && quiet == _patience) {
    line = named ? _flownHome.book : _flownHome.anything;
  } else if (riding && quiet < _patience) {
    line = pick(_onTheRoad);
  } else if (named && quiet >= 2 && quiet.isEven) {
    line = 'Nobody in “{book}” has moved for ${_count(quiet)} days. What happened next?';
  } else {
    line = pick(_upTheTree);
  }
  return line.replaceAll('{book}', book ?? '');
}

int _dayNumber(DateTime at) =>
    DateTime.utc(at.year, at.month, at.day).millisecondsSinceEpoch ~/ Duration.millisecondsPerDay;

String _count(int days) => days - 2 < _numbers.length ? _numbers[days - 2] : '$days';
