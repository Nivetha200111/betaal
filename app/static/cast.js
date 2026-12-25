// The cast: Betaal, who hangs upside down and gets your story wrong, and King Vikram, who can't stay quiet.
// Betaal's smoke is too heavy to draw live on a phone, so each mood is a short see-through loop.

const MOODS = ["look", "shout", "sly", "glee"];
export const betaal = (mood = "look") =>
  `<picture class="betaal"><source media="(prefers-reduced-motion: reduce)" srcset="/static/betaal/${mood}-still.webp"><img src="/static/betaal/${mood}.webp" width="374" height="502" alt="" draggable="false"></picture>`;
/** Fetches every mood early, so he never blinks out when his face changes. */
export const wake = () => MOODS.forEach((mood) => (new Image().src = `/static/betaal/${mood}.webp`));

/* King Vikram is ink on paper. */
const K="#231a1c",R="#c9452b",T="#2f7f86",N="#2b3670",S="#c58450",G="#e9b93a";
export const KING_DEFS=`<pattern id="hat" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(-48)"><rect width="1.9" height="5" fill="${K}"/></pattern><filter id="rough" x="-5%" y="-5%" width="110%" height="110%"><feTurbulence type="fractalNoise" baseFrequency=".05" numOctaves="2" seed="7" result="t"/><feDisplacementMap in="SourceGraphic" in2="t" scale="2.6"/></filter>`;
const st=(d,w=4,c=K,f="none",x="")=>`<path d="${d}" fill="${f}" stroke="${c}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round" ${x}/>`;
function vikram({mouth=0,look=[-1,0],blink=0,shout=0}={}){
  const lid=shout?0:.42;
  return `<g filter="url(#rough)">
  ${st('M312 208 Q350 150 334 110 Q376 142 352 208 Q340 226 318 226Z',4.5,K,R)}${st('M326 204 Q348 164 343 134 M334 206 Q356 176 353 156',2.4)}
  ${st('M230 366 L228 398 Q168 404 140 478 H404 V424 Q356 396 306 392 L304 344Z',5,K,N)}
  ${st('M236 360 L232 402 Q262 424 306 396 L304 344Z',4.5,K,S)}<path d="M240 372 Q272 388 304 356 L304 384 Q270 400 236 388Z" fill="url(#hat)" opacity=".85"/>
  ${st('M228 396 Q262 428 308 390 L322 400 Q268 456 214 402Z',4.5,K,G)}${[[228,411],[243,421],[261,426],[280,422],[298,411]].map(([x,y])=>`<circle cx="${x}" cy="${y}" r="4.2" fill="#fffdf0" stroke="${K}" stroke-width="2"/>`).join('')}
  ${st('M250 440 Q252 462 246 480 M262 440 V480',3,G)}<path d="M330 402 Q384 420 404 440 V480 H340 Q352 440 330 402Z" fill="url(#hat)" opacity=".8"/>
  ${st(`M224 258 L220 286 Q205 303 201 313 Q202 321 215 321 L213 ${329} Q208 334 213 ${340+shout*3} L216 ${346+mouth*12} Q216 ${362+mouth*13} 238 ${374+mouth*9} Q268 ${382+mouth*5} 292 362 L312 322 L310 258Z`,5,K,S)}
  <path d="M296 296 L312 296 L308 330 L292 362 Q268 380 246 376 Q284 356 296 296Z" fill="url(#hat)" opacity=".8"/>
  ${st('M288 262 L310 262 L324 352 Q316 372 302 366 Q296 340 299 322 L280 322 Q284 300 278 268Z',3,K,K)}${st('M306 286 Q312 316 310 344',2.2,'#6aa0b0')}
  ${st('M284 296 Q302 288 303 306 Q302 324 288 326 Q280 316 284 296Z',4,K,S)}${st('M289 303 Q296 302 295 313',2.4)}<circle cx="290" cy="334" r="6.5" fill="${G}" stroke="${K}" stroke-width="3"/>
  ${blink>.7?st('M222 296 Q236 302 250 295',4.5):`<path d="M221 294 Q234 ${276-shout*7} 252 291 Q240 ${306+shout*5} 221 298Z" fill="#fffdf0" stroke="${K}" stroke-width="4"/><circle cx="${234+look[0]*4}" cy="${294+look[1]*4}" r="5.6" fill="${K}"/><path d="M219 293 Q234 ${276-shout*7} 254 290 L252 ${290+lid*7} Q236 ${288+lid*8} 220 ${293+lid*6}Z" fill="${S}" stroke="${K}" stroke-width="3"/>`}
  ${shout?st('M216 282 L252 268',8):st('M217 277 Q236 268 256 275',8)}${shout?'':st('M224 306 Q234 311 244 307',2.4)}
  ${mouth>.08?`<path d="M212 331 Q230 ${331-mouth*3} 246 ${333-mouth*4} Q247 ${342+mouth*20} 230 ${346+mouth*18} Q214 ${344+mouth*10} 212 331Z" fill="${K}" stroke="${K}" stroke-width="3"/><path d="M216 332 L243 ${333-mouth*3} L242 339 L217 338Z" fill="#fffdf0"/><path d="M222 ${344+mouth*12} Q232 ${336+mouth*13} 242 ${342+mouth*12} Q234 ${350+mouth*13} 222 ${344+mouth*12}Z" fill="${R}"/>`:st('M213 336 Q228 331 243 336 M247 332 Q252 339 247 345',4)}
  ${st('M212 262 Q196 206 246 188 Q312 174 324 226 Q328 250 316 266Z',5,K,R)}${st('M226 246 Q236 202 290 192 M248 250 Q264 214 316 208 M278 252 Q292 232 322 230',3)}<path d="M296 190 Q330 206 322 262 L300 264 Q318 226 296 190Z" fill="url(#hat)" opacity=".7"/>
  ${st('M208 252 Q262 236 320 250 L317 272 Q262 258 211 274Z',5,K,G)}${st('M214 252 L206 226 L224 236 L232 208 L244 232 L262 222 L262 244Z',4.5,K,G)}<path d="M232 224 L240 240 L232 254 L224 240Z" fill="${T}" stroke="${K}" stroke-width="3"/><circle cx="262" cy="256" r="4" fill="${R}" stroke="${K}" stroke-width="2"/><circle cx="286" cy="257" r="4" fill="${R}" stroke="${K}" stroke-width="2"/></g>`;
}
export const king = (mood) => `<svg class="king" viewBox="132 98 276 380" aria-hidden="true">${vikram(mood === "shout" ? { shout: 1, mouth: 0.85, look: [-1, -0.4] } : { look: [-1, -0.7] })}</svg>`;

/** The one place everything happens: a moonlit night, printed in dots. The moon sits at x, y with radius r. */
export const night = (x = 300, y = 120, r = 74) =>
  `<div class="bg"><svg viewBox="0 0 390 844" preserveAspectRatio="xMidYMid slice"><rect width="390" height="844" fill="url(#sky)"/><rect y="330" width="390" height="514" fill="url(#mist)" mask="url(#rise)"/>${[[22, 86], [372, 104], [300, 16], [12, 330], [380, 402]].map(([a, b], i) => `<circle cx="${a}" cy="${b}" r="${i % 3 ? 1.2 : 2}" fill="#f6ead0" opacity=".6"/>`).join("")}${r ? `<circle cx="${x}" cy="${y}" r="${r * 1.28}" fill="#f3dfa0" opacity=".1"/><circle cx="${x}" cy="${y}" r="${r}" fill="#f0dca0"/><g fill="#d9bf78" opacity=".55"><circle cx="${x + r * 0.34}" cy="${y - r * 0.4}" r="${r * 0.17}"/><circle cx="${x + r * 0.55}" cy="${y + r * 0.2}" r="${r * 0.1}"/><circle cx="${x - r * 0.5}" cy="${y + r * 0.52}" r="${r * 0.13}"/></g>` : ""}</svg></div>`;
export const NIGHT_DEFS = `<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#12173a"/><stop offset=".55" stop-color="#1f2c5c"/><stop offset="1" stop-color="#2b6474"/></linearGradient><linearGradient id="up" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#000"/><stop offset="1" stop-color="#fff"/></linearGradient><mask id="rise" maskUnits="userSpaceOnUse" x="0" y="330" width="390" height="514"><rect y="330" width="390" height="514" fill="url(#up)"/></mask><pattern id="mist" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(28)"><circle cx="4" cy="4" r="1.5" fill="#6db3b3" opacity=".5"/></pattern>`;
