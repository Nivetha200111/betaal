import 'package:betaal/knocks.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  final evening = DateTime(2026, 12, 26, 18);
  const book = 'Crime and Punishment';

  test('knocks once a day for two weeks, at the time they picked', () {
    final all = knocks(now: evening, hour: 20, minute: 30);
    expect(all, hasLength(14));
    for (final (i, knock) in all.indexed) {
      expect(knock.at, DateTime(2026, 12, 26 + i, 20, 30));
    }
    expect(all.last.says, contains('stop knocking'));
  });

  test('starts tomorrow if the time has passed, or they have told a page today', () {
    final tomorrow = DateTime(2026, 12, 27);
    expect(knocks(now: evening, hour: 9, minute: 0).first.at, tomorrow.add(const Duration(hours: 9)));
    expect(
      knocks(now: evening, hour: 20, minute: 0, toldToday: true).first.at,
      tomorrow.add(const Duration(hours: 20)),
    );
  });

  test('names their book, and counts the days it has waited', () {
    final all = knocks(now: evening, hour: 20, minute: 30, book: book);
    expect(all.take(13).every((knock) => knock.says.contains('“$book”')), isTrue);
    expect(all[2].says, contains('for two days'));
    expect(all[12].says, contains('for twelve days'));
    for (var i = 1; i < all.length; i++) {
      expect(all[i].says, isNot(all[i - 1].says));
    }
  });

  test('never names a book when there is none on the go', () {
    for (final none in [null, '']) {
      final all = knocks(now: evening, hour: 20, minute: 30, book: none);
      expect(all.any((knock) => knock.says.contains('“') || knock.says.contains('{')), isFalse);
    }
  });

  test(
    'warns on the second quiet day, flies home on the third, and never says it is on the road after that',
    () {
      for (final title in [book, null]) {
        final all = knocks(
          now: evening,
          hour: 20,
          minute: 30,
          book: title,
          toldToday: true,
          road: Road(last: evening, riding: true),
        );
        expect(all[0].says, isNot(contains('tree')));
        expect(all[1].at, DateTime(2026, 12, 28, 20, 30));
        expect(all[1].says, contains('or I’m flying back to my tree'));
        expect(all[2].says, contains('flew home'));
        expect(
          all.skip(3).any((knock) => knock.says.contains('O king') || knock.says.contains('or I’m flying')),
          isFalse,
        );
        expect(all.where((knock) => knock.says.contains('or I’m flying')), hasLength(1));
        expect({
          for (final knock in all) DateTime(knock.at.year, knock.at.month, knock.at.day),
        }, hasLength(14));
        for (var i = 1; i < all.length; i++) {
          expect(all[i].says, isNot(all[i - 1].says));
        }
      }
    },
  );

  test('counts quiet days from the last page, not from the last look at the app', () {
    final yesterday = Road(last: DateTime(2026, 12, 25), riding: true);
    final all = knocks(now: evening, hour: 20, minute: 30, book: book, road: yesterday);
    expect(all[1].says, contains('or I’m flying back to my tree'));
    expect(all[3].says, contains('for four days'));
    final long = Road(last: DateTime(2026, 11, 26), riding: true);
    expect(
      knocks(now: evening, hour: 20, minute: 30, book: book, road: long).first.says,
      contains('for 30 days'),
    );
  });

  test('never threatens to leave when he is already up his tree', () {
    final flown = Road(last: DateTime(2026, 12, 26), riding: false);
    final all = knocks(now: evening, hour: 20, minute: 30, road: flown);
    expect(
      all.any((knock) => knock.says.contains('or I’m flying') || knock.says.contains('O king')),
      isFalse,
    );
  });
}
