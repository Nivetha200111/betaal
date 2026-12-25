// The panel kit: everything Retold can draw. A scene is a small description, such as
// {place:"forest", who:["🦊"], sound:"SNIFF!", say:"Who's there?", mood:"tense"}.
// Sarvam's model picks the description; this file does the drawing.

let made=0;
const K='#15110f',Y='#ffc91f',B='#1f4fa8',N='#122a5c',R='#ee4b2b';
export const esc=(t)=>String(t??'').replace(/[&<>"']/g,(c)=>`&#${c.charCodeAt(0)};`);
export const DEFS=`<pattern id="d1" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(38)"><circle cx="3.5" cy="3.5" r="1.7" fill="#15110f"/></pattern>
<pattern id="d2" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(38)"><circle cx="3.5" cy="3.5" r="2.7" fill="#15110f"/></pattern>
<pattern id="dr" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(38)"><circle cx="4" cy="4" r="2.3" fill="#ee4b2b"/></pattern>
<pattern id="db" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(38)"><circle cx="4" cy="4" r="2.2" fill="#4d86dd"/></pattern>
<pattern id="dw" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(38)"><circle cx="4" cy="4" r="2" fill="#fff"/></pattern>
<pattern id="hatch" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(-52)"><rect width="2.6" height="7" fill="#15110f"/></pattern>
<filter id="ink" x="-10%" y="-10%" width="120%" height="120%"><feTurbulence type="fractalNoise" baseFrequency=".035" numOctaves="2" seed="4" result="t"/><feDisplacementMap in="SourceGraphic" in2="t" scale="5"/></filter>
<!-- anything can be a character: an emoji, reprinted in the same three inks -->
<filter id="inkR" x="-20%" y="-20%" width="140%" height="140%" color-interpolation-filters="sRGB"><feColorMatrix in="SourceGraphic" type="matrix" values=".3 .59 .11 0 0 .3 .59 .11 0 0 .3 .59 .11 0 0 0 0 0 1 0"/><feComponentTransfer result="flat"><feFuncR type="discrete" tableValues=".08 .08 .93 1 .99"/><feFuncG type="discrete" tableValues=".07 .07 .29 .79 .96"/><feFuncB type="discrete" tableValues=".06 .06 .17 .12 .87"/></feComponentTransfer><feMorphology in="SourceAlpha" operator="dilate" radius="3.4" result="fat"/><feFlood flood-color="#15110f"/><feComposite in2="fat" operator="in" result="line"/><feMerge result="all"><feMergeNode in="line"/><feMergeNode in="flat"/></feMerge><feTurbulence type="fractalNoise" baseFrequency=".035" numOctaves="2" seed="4" result="t"/><feDisplacementMap in="all" in2="t" scale="4"/></filter>
<filter id="inkB" x="-20%" y="-20%" width="140%" height="140%" color-interpolation-filters="sRGB"><feColorMatrix in="SourceGraphic" type="matrix" values=".3 .59 .11 0 0 .3 .59 .11 0 0 .3 .59 .11 0 0 0 0 0 1 0"/><feComponentTransfer result="flat"><feFuncR type="discrete" tableValues=".08 .08 .12 .56 .99"/><feFuncG type="discrete" tableValues=".07 .07 .31 .70 .96"/><feFuncB type="discrete" tableValues=".06 .06 .66 .94 .87"/></feComponentTransfer><feMorphology in="SourceAlpha" operator="dilate" radius="3.4" result="fat"/><feFlood flood-color="#15110f"/><feComposite in2="fat" operator="in" result="line"/><feMerge result="all"><feMergeNode in="line"/><feMergeNode in="flat"/></feMerge><feTurbulence type="fractalNoise" baseFrequency=".035" numOctaves="2" seed="4" result="t"/><feDisplacementMap in="all" in2="t" scale="4"/></filter>`;

/* lettering */
export const sfx=(t,x,y,s,f=Y,r=-8)=>`<g transform="translate(${x} ${y}) rotate(${r})" font-family="Bangers" font-size="${s}" text-anchor="middle" letter-spacing="1.5"><text x="4" y="4" fill="${K}" stroke="${K}" stroke-width="${s*.2}" stroke-linejoin="round">${t}</text><text fill="${f}" stroke="${K}" stroke-width="${s*.13}" stroke-linejoin="round" paint-order="stroke">${t}</text></g>`;
export const bub=(lines,x,y,w,tail,s=17)=>{const h=lines.length*s*1.12+17;return `<path d="M${x+w*.35} ${y+h-6}L${tail[0]} ${tail[1]}L${x+w*.55} ${y+h-6}z" fill="#fff" stroke="${K}" stroke-width="4.5" stroke-linejoin="round"/><rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${h*.46}" fill="#fff" stroke="${K}" stroke-width="4.5"/><path d="M${x+w*.35+4} ${y+h-7}h${w*.2-8}v6h-${w*.2-8}z" fill="#fff"/><g font-family="Bangers" font-size="${s}" letter-spacing=".6" text-anchor="middle">${lines.map((l,i)=>`<text x="${x+w/2}" y="${y+s+7+i*s*1.12}">${l}</text>`).join('')}</g>`};
export const rays=(cx,cy,c,n=26,o=1)=>{let d='';for(let i=0;i<n;i++){const a=i/n*6.283,w=.045+(i%3)*.02;d+=`M${cx} ${cy}L${cx+600*Math.cos(a-w)} ${cy+600*Math.sin(a-w)}L${cx+600*Math.cos(a+w)} ${cy+600*Math.sin(a+w)}z`}return `<path d="${d}" fill="${c}" opacity="${o}"/>`};
/* animals: solid ink, lit edges */
const FACE='M0 0L24 27Q50 13 76 27L100 0L97 50L78 76L62 106Q50 114 38 106L22 76L3 50Z';
const BODY='M4 100C-10 74 4 50 32 45C62 35 98 40 120 33L134 15L137-3L149 11L160-1L163 18L192 32L193 40L170 46C161 53 159 64 155 73L158 127H145L139 86C116 90 92 88 71 81L64 101L71 127H57L47 101L44 75C35 67 28 71 24 82C22 95 14 104 4 100Z';
const eyes=(x,y,s,c=Y,m=0)=>`<g transform="translate(${x} ${y}) scale(${s})" fill="${c}"><path d="M-22 -${m?3:7}L-6 1Q-13 8-20 4z"/><path d="M22 -${m?3:7}L6 1Q13 8 20 4z"/></g>`;
const ART={
 // 1. Father Wolf wakes
 a:(q)=>`<rect width="240" height="200" fill="#ff8f2b"/>${rays(120,120,'#ffb648',22)}<rect width="240" height="200" fill="url(#dr)" opacity=".55"/>
 <g filter="url(#ink)"><path d="M-10 210C0 150 40 128 120 128S240 150 250 210z" fill="${K}"/><g transform="translate(44 22) scale(1.5)"><path d="${FACE}" fill="${K}"/><path d="M9 15L22 33L14 47zM91 15L78 33L86 47z" fill="#7a6a60"/><path d="M50 22L60 44L74 54L66 70L50 62L34 70L26 54L40 44z" fill="#8f8075"/><path d="M50 22L60 44L74 54L66 70L50 62z" fill="url(#d1)"/>
 <path d="M34 72Q50 62 66 72L62 100Q50 110 38 100z" fill="#7d1512"/><path d="M39 71l4 12 4-13zM53 70l4 13 4-12z" fill="#fff"/><path d="M42 98Q50 84 58 98Q50 106 42 98z" fill="${R}"/><path d="M42 60h16l-8 9z" fill="${K}"/>
 <path d="M22 45q9 6 18 3M60 48q9 3 18-3" stroke="#fff6c9" stroke-width="3.4" fill="none" stroke-linecap="round"/></g></g>${sfx('YAAAWN!',116,40,42,Y,-5)}`,
 // 2. Mother Wolf and four cubs in the dark
 b:(q)=>`<rect width="240" height="200" fill="${K}"/><g filter="url(#ink)"><path d="M56-10C50 50 90 84 140 80S216 40 206-10z" fill="${B}"/><path d="M56-10C50 50 90 84 140 80S216 40 206-10z" fill="url(#db)" opacity=".7"/><circle cx="160" cy="26" r="27" fill="#fff3bd"/><path d="M174 4a27 27 0 0 1 0 45 32 32 0 0 0 0-45z" fill="url(#d1)"/>
 <path d="M20 118Q60 88 104 100M120 98q40-6 80 30" stroke="#5b7fc4" stroke-width="3" fill="none"/></g>${eyes(118,112,1.35)}${eyes(56,150,.66,'#fff')}${eyes(88,174,.66,'#fff')}${eyes(126,176,.66,'#fff')}${eyes(160,152,.66,'#fff')}${sfx('squeak!',108,152,20,'#fff',-6)}`,
 // 3. Time to hunt
 c:(q)=>`<rect width="380" height="200" fill="${N}"/><rect width="380" height="200" fill="url(#db)" opacity=".45"/><circle cx="238" cy="92" r="96" fill="#fff0ae"/><path d="M286 9a96 96 0 0 1 0 166 120 120 0 0 0 0-166z" fill="url(#d1)" opacity=".8"/><circle cx="204" cy="60" r="13" fill="#eed685"/><circle cx="230" cy="120" r="8" fill="#eed685"/>
 <g filter="url(#ink)"><path d="M-10 210V166Q60 140 120 158T260 150T400 172V210z" fill="${K}"/><g transform="translate(336 38) scale(-.94 .94)"><path d="${BODY}" fill="${K}"/><path d="M32 45C62 35 98 40 120 33L134 15" stroke="#8fb2ef" stroke-width="3.5" fill="none"/></g><path d="M30 170l5-26 5 26M52 164l4-20 5 20M330 166l5-28 6 28" stroke="${K}" stroke-width="6"/></g><path d="M176 57l9 2-6 5z" fill="${Y}"/>${q?'':bub(['TIME TO','HUNT!'],18,20,112,[152,76],25)}`,
 // 4. The jackal in the cave mouth
 d:(q)=>`<rect width="240" height="200" fill="${K}"/><g filter="url(#ink)"><path d="M34 210C20 90 60 22 120 20S222 88 208 210z" fill="#3767bd"/><path d="M34 210C20 90 60 22 120 20S222 88 208 210z" fill="url(#dw)" opacity=".25"/><path d="M92 150L20 214H200L150 150z" fill="${K}" opacity=".9"/><g transform="translate(66 64) scale(.6 .72)"><path d="M4 100C-24 60-8 30 30 42C62 35 98 40 120 33L130 12L128-22L149 8L166-18L163 18L200 34L200 41L170 46C161 53 159 64 155 73L158 127H145L139 86C116 90 92 88 71 81L64 101L71 127H57L47 101L44 75C35 72 30 80 24 92C20 106 14 110 4 100Z" fill="${K}"/></g></g><path d="M163 84l10 1-6 6z" fill="${Y}"/>${q?'':bub(['GOOD LUCK,','CHIEF...'],20,12,112,[142,82],17)}`,
 // 4, as the friend invents it
 x:(q)=>`<rect width="240" height="200" fill="#ee4b2b"/>${rays(120,110,'#ff7552',24)}<g filter="url(#ink)"><path d="M54 210C46 90 70 38 122 38S196 92 190 210L168 186L146 208L122 186L98 208L76 186z" fill="#fff" stroke="${K}" stroke-width="7" stroke-linejoin="round"/><path d="M150 46C184 70 194 130 190 210L168 186L150 204C166 150 166 90 150 46z" fill="url(#d1)"/><ellipse cx="102" cy="92" rx="12" ry="18" fill="${K}"/><ellipse cx="142" cy="92" rx="12" ry="18" fill="${K}"/><circle cx="106" cy="85" r="4" fill="#fff"/><circle cx="146" cy="85" r="4" fill="#fff"/><path d="M98 126q24 34 48 0z" fill="#7d1512" stroke="${K}" stroke-width="5"/><path d="M112 134h16v16q-8 8-16 0z" fill="${R}"/></g>${sfx('BOO!',186,48,44,Y,10)}`,
 // 5. Everyone is fed up with him
 e:(q)=>`<rect width="240" height="200" fill="${Y}"/>${rays(210,70,'#ffe48a',30)}<rect y="120" width="240" height="80" fill="url(#d1)" opacity=".35"/><g filter="url(#ink)"><g transform="translate(16 72) rotate(-9 90 60) scale(.74)"><path d="M4 74C-26 60-20 26 30 42C62 35 98 40 120 33L128 10L130-20L149 9L168-16L163 18L200 34L200 41L170 46C164 58 166 66 178 78L206 104L196 114L160 90L139 84C116 90 92 88 71 81L36 100L4 122L-4 110L44 72C30 72 18 84 4 74Z" fill="${K}"/><path d="M158 28l12-3-3 9z" fill="${Y}"/><path d="M186 44q24 4 18 30q-10-4-16 8q-10-18-2-38z" fill="${R}" stroke="${K}" stroke-width="4"/></g><path d="M4 92h34M-4 118h28M10 146h40M14 172h210" stroke="${K}" stroke-width="5" stroke-linecap="round"/></g>${q?'':sfx('HEE HEE!',92,44,34,'#fff',-7)}`};
/* the friend: their head is an empty speech balloon. `full` (0 to 1) is how much of the story has reached it. */
const HEAD='M58 74C104 18 276 2 334 66C378 118 376 232 326 280C284 316 206 318 162 308L92 360L106 288C30 262 14 132 58 74Z';
export function friend(m,at='width="100%"',full=0){const g=m=='shout',l=m=='sly',n=++made,top=318-Math.min(1,full)*300;
 return `<svg class="${g?'jit':'bob'}" viewBox="0 0 390 440" ${at} aria-hidden="true"><clipPath id="h${n}"><path d="${HEAD}"/></clipPath><g filter="url(#ink)">
 <path d="M196 300C190 330 192 348 186 372M236 300C234 330 238 348 244 372" stroke="${K}" stroke-width="10" fill="none"/>
 <path d="M52 456C56 392 110 366 172 364Q214 392 258 364C322 368 372 398 378 456Z" fill="${B}" stroke="${K}" stroke-width="10" stroke-linejoin="round"/><path d="M262 370C322 374 370 402 376 456H290z" fill="url(#d2)" opacity=".8"/>
 <path d="${HEAD}" fill="#fffdf4"/><g clip-path="url(#h${n})">${full?`<path d="M0 ${top}q32-16 65 0t65 0t65 0t65 0t65 0t65 0V380H0z" fill="${Y}"/><path d="M0 ${top}q32-16 65 0t65 0t65 0t65 0t65 0t65 0" fill="none" stroke="${K}" stroke-width="6"/>`:''}<path d="M300 20C330 120 320 240 236 330H400V20z" fill="url(#d1)" opacity=".5"/></g>
 <path d="${HEAD}" fill="none" stroke="${K}" stroke-width="13" stroke-linejoin="round"/>
 <path d="M196 26C180-8 214-26 222-4C228 14 204 14 208-2M238 24C246 2 262-2 270 6" stroke="${K}" stroke-width="9" fill="none" stroke-linecap="round"/>
 <path d="${g?'M78 62Q112 22 156 44M232 40Q274 20 306 56':l?'M84 100L160 116M236 74Q276 40 312 76':'M88 92Q118 66 154 80M238 78Q270 62 300 86'}" stroke="${K}" stroke-width="17" fill="none" stroke-linecap="round"/>
 <ellipse cx="122" cy="146" rx="${l?34:38}" ry="${l?22:g?46:40}" fill="#fff" stroke="${K}" stroke-width="9"/><ellipse cx="270" cy="140" rx="29" ry="${l?20:g?38:31}" fill="#fff" stroke="${K}" stroke-width="9"/>
 <ellipse cx="${l?106:g?124:134}" cy="${g?146:152}" rx="${g?9:17}" ry="${g?11:19}" fill="${K}"/><ellipse cx="${l?256:g?270:280}" cy="${g?140:145}" rx="${g?8:14}" ry="${g?10:16}" fill="${K}"/>
 <circle cx="70" cy="214" r="21" fill="url(#dr)"/><circle cx="326" cy="204" r="19" fill="url(#dr)"/>
 ${g?`<path d="M118 208Q200 188 290 202Q300 282 214 292Q124 286 118 208Z" fill="${K}"/><path d="M150 268Q196 226 254 262Q240 284 206 286Q168 284 150 268z" fill="${R}"/><path d="M172 199l4 27 25 2 2-32zM210 195l2 24 20-1 1-24z" fill="#fffdf4"/>`
 :l?`<path d="M128 226Q206 276 296 206Q286 272 218 280Q146 278 128 226Z" fill="#fffdf4" stroke="${K}" stroke-width="9" stroke-linejoin="round"/><path d="M164 243l6 30M204 249l2 28M246 240l-6 32" stroke="${K}" stroke-width="5"/>`
 :`<path d="M160 236Q196 226 208 240T256 232" stroke="${K}" stroke-width="12" fill="none" stroke-linecap="round"/>`}</g></svg>`}
/** A background printed in dots that grow towards the bottom. */
export const fade=(paper,dot)=>`<rect width="390" height="844" fill="${paper}"/>${Array.from({length:62},(_,i)=>`<path d="M${i%2*7} ${i*14}H400" stroke="${dot}" stroke-width="${(i/61)**1.4*17+.6}" stroke-linecap="round" stroke-dasharray="0 14"/>`).join('')}`;

/* places: w and h are the panel's own size */
const fill=(w,h,c)=>`<rect width="${w}" height="${h}" fill="${c}"/>`;
const ink=(d,c=K,extra='')=>`<path d="${d}" fill="${c}" ${extra}/>`;
const line=(d,c=K,s=5)=>`<path d="${d}" fill="none" stroke="${c}" stroke-width="${s}" stroke-linecap="round" stroke-linejoin="round"/>`;
const TINT={calm:['#1f4fa8','#2f63c0'],happy:['#ffc91f','#ffe07a'],tense:['#122a5c','#1f4fa8'],sad:['#3b5c93','#5677ae'],angry:['#ee4b2b','#ff7a4d']};
const steps=(w,n,f)=>Array.from({length:n},(_,i)=>f(i*w/n,i)).join('');
const PLACE={
 burst:(w,h,[a,b])=>fill(w,h,a)+rays(w/2,h*.55,b,26)+`<rect y="${h*.6}" width="${w}" height="${h*.4}" fill="url(#d1)" opacity=".22"/>`,
 day:(w,h)=>fill(w,h,'#fff3c4')+`<circle cx="${w*.82}" cy="38" r="25" fill="${R}" stroke="${K}" stroke-width="5"/>`+ink(`M${w*.1} 58q4-22 26-18q14-20 34-2q24-4 22 20z`,'#fff',`stroke="${K}" stroke-width="4"`)+ink(`M0 ${h*.74}Q${w*.3} ${h*.62} ${w*.55} ${h*.72}T${w} ${h*.68}V${h}H0z`,'#ee4b2b',`stroke="${K}" stroke-width="5"`),
 night:(w,h)=>fill(w,h,N)+`<rect width="${w}" height="${h}" fill="url(#db)" opacity=".45"/><circle cx="${w*.76}" cy="50" r="33" fill="#fff0ae"/>`+ink(`M0 ${h*.78}Q${w*.35} ${h*.66} ${w*.6} ${h*.76}T${w} ${h*.72}V${h}H0z`),
 sunset:(w,h)=>fill(w,h,'#ff8f2b')+rays(w/2,h*.7,'#ffb648',24)+`<circle cx="${w/2}" cy="${h*.7}" r="46" fill="${Y}"/>`+ink(`M0 ${h*.76}H${w}V${h}H0z`,'#ee4b2b',`stroke="${K}" stroke-width="5"`),
 forest:(w,h)=>fill(w,h,'#ffc91f')+`<rect width="${w}" height="${h}" fill="url(#d1)" opacity=".14"/>`+steps(w,Math.round(w/52),(x,i)=>ink(`M${x+8+i%2*8} ${h}l5-${h*.95}h17l6 ${h*.95}z`,i%2?'#1f4fa8':'#122a5c'))+ink(`M0 0H${w}V30q-20 22-42 4q-22 26-46 4q-24 24-50 0q-24 24-52 2q-24 20-50-2z`,'#122a5c')+ink(`M0 ${h*.86}Q${w/2} ${h*.78} ${w} ${h*.86}V${h}H0z`,'#1f4fa8',`stroke="${K}" stroke-width="5"`),
 cave:(w,h)=>fill(w,h,K)+ink(`M${w*.14} ${h}C${w*.08} ${h*.45} ${w*.25} 18 ${w/2} 16S${w*.92} ${h*.44} ${w*.86} ${h}z`,'#3767bd')+`<path d="M${w*.14} ${h}C${w*.08} ${h*.45} ${w*.25} 18 ${w/2} 16S${w*.92} ${h*.44} ${w*.86} ${h}z" fill="url(#dw)" opacity=".25"/>`,
 city:(w,h)=>fill(w,h,'#ffc91f')+`<rect width="${w}" height="${h}" fill="url(#dr)" opacity=".3"/>`+steps(w,Math.round(w/44),(x,i)=>{const t=[58,28,80,44,66][i%5];return ink(`M${x} ${h}V${t}h40V${h}z`,i%2?'#122a5c':'#1f4fa8',`stroke="${K}" stroke-width="4"`)+[0,1,2,3].map(j=>`<path d="M${x+9} ${t+14+j*24}h8v10h-8zM${x+24} ${t+14+j*24}h8v10h-8z" fill="${(i+j)%3?Y:N}"/>`).join('')})+ink(`M0 ${h*.86}H${w}V${h}H0z`,'#15110f',`stroke="${K}" stroke-width="5"`),
 room:(w,h)=>fill(w,h,'#ffe07a')+`<rect width="${w}" height="${h}" fill="url(#dr)" opacity=".12"/><rect x="${w*.62}" y="22" width="${w*.28}" height="70" fill="#fff3c4" stroke="${K}" stroke-width="6"/>`+line(`M${w*.76} 22v70M${w*.62} 57h${w*.28}`)+ink(`M0 ${h*.76}H${w}V${h}H0z`,'#ee4b2b',`stroke="${K}" stroke-width="5"`),
 sea:(w,h)=>fill(w,h,'#fff3c4')+[0,1,2].map(i=>ink(`M-20 ${h*(.55+i*.16)}`+Array.from({length:10},()=>`q12-18 26 0t26 0`).join('')+`V${h+9}H-20z`,['#8fb2ef','#4d86dd',B][i],`stroke="${K}" stroke-width="5"`)).join(''),
 mountain:(w,h)=>fill(w,h,'#ffe07a')+ink(`M-10 ${h}L${w*.3} 40L${w*.56} ${h*.7}L${w*.76} 66L${w+10} ${h}z`,'#1f4fa8',`stroke="${K}" stroke-width="6" stroke-linejoin="round"`)+ink(`M${w*.3} 40l-24 40 14-6 12 12 12-12 14 6z`,'#fff',`stroke="${K}" stroke-width="4"`)+ink(`M0 ${h*.86}Q${w/2} ${h*.76} ${w} ${h*.86}V${h}H0z`,'#ee4b2b',`stroke="${K}" stroke-width="5"`),
 rain:(w,h)=>fill(w,h,'#4d86dd')+ink(`M-10-10H${w+10}V26q-22 28-46 4q-26 28-54 2q-26 26-52 0q-30 26-60-4z`,'#122a5c')+steps(w,Math.round(w/16),(x,i)=>line(`M${x+12} ${44+i%4*30}l-9 28`,'#c7dcf5',3))+ink(`M0 ${h*.86}H${w}V${h}H0z`,'#122a5c'),
 space:(w,h)=>fill(w,h,'#141233')+steps(w,24,(x,i)=>`<circle cx="${x+6}" cy="${(i*67)%h}" r="${1.5+i%3}" fill="#fff"/>`)+`<circle cx="${w*.8}" cy="46" r="27" fill="${R}" stroke="${K}" stroke-width="5"/><ellipse cx="${w*.8}" cy="46" rx="46" ry="9" fill="none" stroke="${Y}" stroke-width="6" transform="rotate(-18 ${w*.8} 46)"/>`+ink(`M0 ${h*.86}Q${w/2} ${h*.74} ${w} ${h*.86}V${h}H0z`,'#1f4fa8',`stroke="${K}" stroke-width="5"`),
 paper:(w,h)=>fill(w,h,'#fdf6e0')+steps(w,Math.round(w/22),x=>line(`M${x} 0V${h}`,'#bcd3ee',2))+steps(h,Math.round(h/22),y=>line(`M0 ${y}H${w}`,'#bcd3ee',2)),
};
const wrap=(text,most)=>{const out=[];for(const word of String(text).split(/\s+/)){if(out.length&&(out.at(-1)+' '+word).length<=most)out[out.length-1]+=' '+word;else out.push(word)}return out.slice(0,3)};

/** Draw any scene. Panels are 200 tall and 240 or 380 wide. */
/** `box` is the part of the drawing a slanted panel really shows: its top left, top right, bottom right and bottom left. */
export function scene(s,w=240,h=200,box=[0,w,w,0]){
 const [tl,tr,br,bl]=box,who=(s.who||[]).slice(0,2),lines=s.say?wrap(s.say,13).map(esc):null,sound=esc(s.sound||''),wide=w>300;
 const size=who.length>1?Math.min(wide?98:80,(br-bl)*.4):112,ground=h*.94,warm=!['night','sea','cave','rain','space','city'].includes(s.place)&&!(s.place==='burst'&&s.mood!=='happy');
 const long=t=>t.replace(/&#\d+;/g,'.').length,across=f=>bl+(br-bl)*f;
 let out=(PLACE[s.place]||PLACE.burst)(w,h,TINT[s.mood]||TINT.calm);
 const spot=who.length>1?[across(.27),across(.74)]:[across(.56)];
 who.forEach((e,i)=>{out+=`<ellipse cx="${spot[i]}" cy="${ground-4}" rx="${size*.46}" ry="9" fill="${K}" opacity=".55"/><g transform="translate(${spot[i]} ${ground-size*.16}) ${i?'scale(-1 1)':''} rotate(${i?4:-4})"><text font-size="${size}" text-anchor="middle" filter="url(#${warm?'inkB':'inkR'})">${esc(e)}</text></g>`});
 if(s.mood==='angry'||s.mood==='tense')out+=line(`M8 ${h-60}l22-8M6 ${h-40}l26-4M${w-8} ${h-64}l-22-8M${w-6} ${h-44}l-26-4`);
 const room=tr-tl-20,font=lines?Math.min(18,(room-30)/(Math.max(...lines.map(long))*.52)):0,width=lines?Math.min(room,Math.max(...lines.map(long))*font*.52+32):0;
 // A small panel has room for a bubble or a sound, not both on top of somebody's face.
 if(sound&&(!lines||wide)){const alone=!who.length,free=lines?room-width-24:tr-tl-34,fit=Math.min(alone?74:46,free/(long(sound)*.5));if(fit>13)out+=sfx(sound,lines?tr-12-free/2:(tl+tr)/2,alone?h*.6:wide?66:46,fit,Y,-6)}
 if(lines)out+=bub(lines,tl+10,11,width,[spot[0]-size*.2,ground-size*.72],font);
 return out;
}
const panel=(k,wide,box)=>k.art&&ART[k.art]?k.art==='c'&&!wide?`<g transform="translate(-128 0)">${ART.c(1)}</g>`:wide&&k.art!=='c'?`<g transform="translate(0 -46) scale(1.585)">${ART[k.art](1)}</g>`:ART[k.art]():scene(k,wide?380:240,200,box);
/** One scene as a picture, without its speech bubble. */
export function picture(k,wide){const w=wide?380:240;return `<svg viewBox="0 ${wide?22:0} ${w} ${wide?156:200}" width="100%" preserveAspectRatio="xMidYMid slice" aria-hidden="true">${k.art?panel(k,wide):scene({...k,say:''},w)}</svg>`}
/* the page you make: a blank panel for each part, until you tell it */
const ROW1=[{p:'12,12 224,12 200,194 12,194',at:[2,6,.96]},{p:'236,12 378,12 378,194 212,194',at:[192,6,.96]}];
const LAYOUT={
 3:[{p:'12,12 378,12 378,194 12,206',at:[0,4,1.03],wide:1},{p:'12,218 378,206 378,386 12,398',at:[0,200,1.03],wide:1},{p:'12,410 378,398 378,590 12,590',at:[0,394,1.03],wide:1}],
 4:[...ROW1,{p:'12,205 378,205 378,386 12,398',at:[0,200,1.03],wide:1},{p:'12,410 378,398 378,590 12,590',at:[0,394,1.03],wide:1}],
 5:[...ROW1,{p:'12,205 378,205 378,372 12,392',at:[8,200,.985],wide:1},{p:'12,403 182,394 206,590 12,590',at:[0,390,1.02]},{p:'194,393 378,383 378,590 218,590',at:[180,378,1.07]}],
};
/** A comic page. Each panel is a scene, or null while it's blank. `fresh` lists the ones that have just landed. */
export function page(panels,fresh=[],at='width="100%"'){const n=++made;return `<svg class="page" viewBox="0 0 390 602" ${at} role="img" aria-label="${panels.filter(Boolean).length} of ${panels.length} panels drawn">${LAYOUT[panels.length].map((l,i)=>{const k=panels[i],pts=l.p.split(' ').map(q=>q.split(',').map(Number)),box=pts.map(q=>Math.max(0,Math.min(l.wide?380:240,(q[0]-l.at[0])/l.at[2]))),mx=pts.reduce((a,q)=>a+q[0],0)/4,my=pts.reduce((a,q)=>a+q[1],0)/4;return `<g class="${fresh.includes(i)?'slam':''}"><clipPath id="p${n}-${i}"><polygon points="${l.p}"/></clipPath><g clip-path="url(#p${n}-${i})">${k?`<g transform="translate(${l.at[0]} ${l.at[1]}) scale(${l.at[2]})">${panel(k,l.wide,box)}</g>`:`<rect width="390" height="602" fill="#fffaf0"/><rect width="390" height="602" fill="url(#db)" opacity=".16"/><text x="${mx}" y="${my+30}" font-family="Bangers" font-size="86" text-anchor="middle" fill="none" stroke="#7fa6e6" stroke-width="4">?</text>`}</g><polygon points="${l.p}" fill="none" stroke="${K}" stroke-width="6" stroke-linejoin="round" filter="url(#ink)"/></g>`}).join('')}</svg>`}
/** One panel on its own. A missing scene is a blank panel. */
export function single(k,w=240,h=200){const n=++made;return `<svg viewBox="0 0 ${w} ${h}" width="100%" aria-hidden="true"><clipPath id="p${n}"><polygon points="6,12 ${w-4},5 ${w-9},${h-5} 10,${h-10}"/></clipPath><g clip-path="url(#p${n})">${k?`<g transform="scale(${w/240} ${w/240})">${panel(k)}</g>`:`<rect width="${w}" height="${h}" fill="#fffaf0"/><rect width="${w}" height="${h}" fill="url(#db)" opacity=".16"/><text x="${w/2}" y="${h/2+34}" font-family="Bangers" font-size="96" text-anchor="middle" fill="none" stroke="#7fa6e6" stroke-width="4">?</text>`}</g><polygon points="6,12 ${w-4},5 ${w-9},${h-5} 10,${h-10}" fill="none" stroke="${K}" stroke-width="6" stroke-linejoin="round" filter="url(#ink)"/></svg>`}
/** Where the first blank panel is, so the reader's voice can scribble in it. */
export const blank=(panels)=>{const i=panels.findIndex(k=>!k);if(i<0)return null;const pts=LAYOUT[panels.length][i].p.split(' ').map(q=>q.split(',').map(Number)),xs=pts.map(q=>q[0]).sort((a,b)=>a-b),ys=pts.map(q=>q[1]).sort((a,b)=>a-b);return{i,x:xs[1]+16,y:ys[1]+14,w:xs[2]-xs[1]-32,h:ys[2]-ys[1]-28}};
