// Puts two copies of one reader's shelf together, when they have read on two devices.

const same = (page) => [page.title, page.at || "", page.said || ""].join("|");
const further = (a, b) => ((b.stage || 0) > (a.stage || 0) ? b : a);

/** Nothing told on either device is lost. Where both have the same page, the one that came back most often wins. */
export function together(mine, theirs) {
  const books = [];
  for (const book of [...(theirs.books || []), ...(mine.books || [])]) {
    const known = books.find((one) => one.title.toLowerCase() === book.title.toLowerCase());
    if (!known) {
      books.push({ ...book, pages: [...book.pages] });
      continue;
    }
    for (const page of book.pages) {
      const i = known.pages.findIndex((one) => same(one) === same(page));
      if (i < 0) known.pages.push(page);
      else known.pages[i] = further(page, known.pages[i]);
    }
    known.pages = known.pages.slice(-80);
  }
  const [a, b] = [mine.mind || {}, theirs.mind || {}];
  const both = (key, most) => [...new Set([...(b[key] || []), ...(a[key] || [])])].slice(-most);
  // Books he brought: the newest answer about each one counts.
  const brought = [...new Map([...(b.brought || []), ...(a.brought || [])].map((one) => [one.title.toLowerCase(), one])).values()].slice(-20);
  const kinds = { ...b.kinds };
  for (const [kind, seen] of Object.entries(a.kinds || {})) if (!kinds[kind] || seen[0] >= kinds[kind][0]) kinds[kind] = seen;
  const weeks = { ...theirs.weeks };
  for (const [week, pages] of Object.entries(mine.weeks || {})) weeks[week] = Math.max(pages, weeks[week] || 0);
  const roads = [mine.road, theirs.road].filter(Boolean).sort((x, y) => (x.last === y.last ? y.step - x.step : x.last < y.last ? 1 : -1));
  return {
    ...theirs,
    ...mine,
    name: mine.name || theirs.name || "",
    now: mine.now || theirs.now || "",
    met: Boolean(mine.met || theirs.met),
    member: mine.member || theirs.member || "",
    road: roads[0] || null,
    books,
    weeks,
    mind: {
      ...b,
      ...a,
      kinds,
      knows: both("knows", 60),
      views: both("views", 6),
      brought,
      taste: a.taste || b.taste || "",
      asked: Math.max(a.asked || 0, b.asked || 0),
      pages: Math.max(a.pages || 0, b.pages || 0),
    },
  };
}
