// The first-time reader's form at /try. Nothing is sent to us: the answers go out as the reader's own message.
const $=i=>document.getElementById(i);
// t: a line to type, l: a longer answer, p: pick one. "more" adds a box under the choices.
const Q=[
 {id:'name',q:'Your first name',t:1,hint:'So I know who said it'},
 {id:'device',q:'What did you use?',p:['Android phone','iPhone','Laptop']},
 {id:'what',q:'In your own words, what is Betaal for?',l:1,hint:'Whatever you understood, even if you think it\'s wrong'},
 {id:'stuck',q:'Where did you first get stuck or confused?',l:1,hint:'What was on the screen? What did you try?'},
 {id:'done',q:'Did you finish a comic?',p:['Yes','No, I gave up','Not sure']},
 {id:'how',q:'Did you talk or type?',p:['Talked','Typed','Both'],more:'Did he get what you said? What did he get wrong?'},
 {id:'best',q:'What was the best bit?',l:1,hint:'Anything that made you smile'},
 {id:'worst',q:'What annoyed you most?',l:1,hint:'Be honest'},
 {id:'again',q:'Would you use it with a book you\'re reading?',p:['Yes','Maybe','No'],more:'Why?'},
];
const text=(id,label,hint,long)=>long?`<textarea id="${id}" aria-label="${label}" placeholder="${hint}"></textarea>`:`<input type="text" id="${id}" aria-label="${label}" placeholder="${hint}" autocomplete="off">`;
$('form').innerHTML=Q.map(({id,q,p,l,hint,more})=>p
 ?`<fieldset><legend>${q}</legend><div class="pick">${p.map((c,i)=>`<input type="radio" name="${id}" id="${id}-${i}" value="${c}"><label for="${id}-${i}">${c}</label>`).join('')}</div>${more?`<div class="more">${text(id+'-more',more,more)}</div>`:''}</fieldset>`
 :`<div><label class="q" for="${id}">${q}</label>${text(id,q,hint,l)}</div>`).join('')
 +`<fieldset><legend>Can we quote you online?</legend><div class="pick">${['Yes, with my name','Yes, no name','No'].map((c,i)=>`<input type="radio" name="quote" id="quote-${i}" value="${c}"><label for="quote-${i}">${c}</label>`).join('')}</div></fieldset>`;
const all=[...Q,{id:'quote',q:'Can we quote you online?',p:1}];
const picked=n=>document.querySelector(`input[name="${n}"]:checked`)?.value||'';
const answers=()=>all.map(({id,q,p,more})=>{const a=[p?picked(id):$(id).value.trim(),more?$(id+'-more').value.trim():''].filter(Boolean).join('. ');return a&&`*${q}*\n${a}`}).filter(Boolean);
const message=()=>['I tried Betaal!',...answers()].join('\n\n');
const update=()=>{$('wa').href='https://wa.me/?text='+encodeURIComponent(message())};
const KEY='betaal-tester';
try{const d=JSON.parse(localStorage.getItem(KEY)||'{}');for(const i in d){const e=$(i);if(!e)continue;if(e.type==='radio')e.checked=true;else e.value=d[i]}}catch{}
const keep=()=>{update();try{localStorage.setItem(KEY,JSON.stringify(Object.fromEntries([...$('form').elements].filter(e=>e.id&&(e.type==='radio'?e.checked:e.value)).map(e=>[e.id,e.type==='radio'?1:e.value]))))}catch{}};
$('form').addEventListener('input',keep);$('form').addEventListener('submit',e=>e.preventDefault());update();
const empty=e=>{if(answers().length)return false;e.preventDefault();$('note').textContent='Answer at least one question first.';return true};
$('wa').onclick=e=>{if(!empty(e))$('note').textContent='WhatsApp should open. Pick the chat and press send. If it doesn\'t open, use the copy button.'};
$('copy').onclick=async e=>{if(empty(e))return;try{await navigator.clipboard.writeText(message());$('note').textContent='Copied. Now paste it in a chat and send it.'}catch{$('note').textContent='Copying was blocked. Use the WhatsApp button, or send a screenshot.'}};
