// Run with node --test tests/ui.test.mjs (Node 22.7 or newer).
import { test } from 'node:test'
import assert from 'node:assert/strict'
import {
  attr, btn, canSend, chatTitle, esc, filterProfiles, portrait, chatProvider, historyPage, uploadStatus
} from '../public/view.js'

test('eligible new chats preselect GPT-OSS 20B',()=>{
 const chat={messages:[]}, person={sample:true}
 assert.equal(chatProvider(chat,person,true),'groq')
 assert.equal(chatProvider(chat,person,false),'local')
 assert.equal(chatProvider(chat,{sample:false,cloudAllowed:true},true),'groq')
 assert.equal(chatProvider(chat,{sample:false,cloudAllowed:true},false),'local')
 assert.equal(chatProvider(chat,{cloudAllowed:false},true),'local')
 assert.equal(chatProvider({messages:[{provider:'groq'}]},{cloudAllowed:false},false),'groq')
 for(const provider of ['local','groq120']){
   assert.equal(chatProvider({messages:[{provider}]},person,true),provider)
 }
})

test('profile and model text are escaped in content and attributes', () => {
 const payload = '<script>alert("bad")</script>\'&'
 assert.equal(esc(payload),'&lt;script&gt;alert(&quot;bad&quot;)&lt;/script&gt;&#39;&amp;')
 assert(!attr('nav',2,payload).includes('<script>'))
 assert(!btn(payload,'question',0,'chats','',payload).includes('<script>'))
})

test('portraits cannot fetch third-party tracking URLs or load SVG payloads', () => {
 for (const url of ['https://example.com/test.jpg','javascript:alert(1)','data:image/svg+xml;base64,PHN2Zy8+']){
   assert(!portrait({picture:url}).includes('<img'))
 }
 assert.match(portrait({picture:'/portraits/lincoln.jpg'}),/<img/)
 assert.match(portrait({picture:'data:image/png;base64,abcd'}),/<img/)
})

test('discovery hides deleted profiles even for their owner, and supports multiword searches', () => {
 const p={display:'Marie Curie',name:'mcurie',description:'Physicist'}
 const profiles=[p,{...p,deleted:50}]
 for (const query of ['@mcurie','marie physicist','CURIE','']) {
   assert.deepEqual(filterProfiles(profiles,query),[p])
 }
 assert.deepEqual(filterProfiles(profiles,'twain'),[])
})

test('chat access is disabled for missing, revoked, deleted or unready profiles', () => {
 const p={ready:true,access:true}
 assert(canSend(p))
 for(const q of [null,undefined,{...p,access:false},{...p,deleted:123},{...p,ready:false}]){
   assert(!canSend(q))
 }
})

test('chat titles are independent and based on the first user message', () => {
 assert.equal(chatTitle({messages:[]}), 'New chat')
 assert.equal(chatTitle({messages:[{role:'assistant',content:'Hi'}, {role:'user',content:'Why?'},{role:'user',content:'How?'}]}),'Why?')
})

test('long histories render at most 40 messages per page without gaps or duplicates',()=>{
 for(const count of [0,1,39,40,41,80,81,10000]){
   const messages=Array.from({length:count},(_,id)=>({id,content:String(id)}))
   let end=count
   const pages=[]
   do{
     const {earlier,items}=historyPage(messages,end)
     assert(items.length<=40)
     assert(earlier===0||earlier<end)
     pages.unshift(items)
     end=earlier
   }while(end>0)
   assert.deepEqual(pages.flat(),messages)
 }
})

test('indexing reports elapsed time without pretending to know progress',()=>{
 assert.equal(uploadStatus(0),'Indexing source · 0m 0s')
 assert.equal(uploadStatus(59),'Indexing source · 0m 59s')
 assert.equal(uploadStatus(60),'Indexing source · 1m 0s')
 assert.equal(uploadStatus(3721),'Indexing source · 62m 1s')
})

test('missing or unusual profile names cannot break chat history',()=>{
 assert.match(portrait({display:'   '}),/>\?<\/span>/)
 assert.match(portrait({display:'🌱'.repeat(40)}),/>🌱<\/span>/)
 assert.match(portrait({display:'<a>'}),/>&lt;<\/span>/)
})

// Exercise the actual module's event handlers with an isolated DOM and delayed HTTP responses.
test('indexed sources do not block navigation or overwrite a later page, and drafts survive failures',async t=>{
 const handlers={}, submitButton={}, toast={}, status={}, error={scrollIntoView(){}}
 const modal={open:true,addEventListener(){},close(){this.open=false},
   querySelector:s=>s==='.dialog-error'?error:status}
 const input={value:'Hello',focus(){},dataset:{}}
 const elements={'#app':{},'#toast':toast,'#modal':modal,'#ingestion':{},'#content':{},
   '#message':input,'#log':{},'#provider':{value:'local'},'.transcript':{insertAdjacentHTML(){}}}
 const doc={body:{classList:{remove(){}}},querySelector:s=>elements[s],
   addEventListener:(type,fn)=>{handlers[type]=fn}}
 const data={email:'user@example.org',profiles:[],chats:[{id:1,name:'Test',profile:3,messages:[]}]}
 const upload=Promise.withResolvers()
 const ok=result=>({ok:true,json:async()=>result})
 let uploads=0
 const sends=[]
 const network=async (path,opts)=>{
   if(path==='/api/state')return ok(data)
   if(path==='/api/addSource'){uploads++;return upload.promise}
   if(path==='/api/send'){sends.push(JSON.parse(opts.body));throw Error('Offline')}
   throw Error('Unexpected request')
 }
 const globals={document:doc,window:{scrollTo(){}},history:{pushState(){}},location:{pathname:'/'},
   fetch:network,FormData:class{constructor(form){return Object.entries(form.fields)}},setTimeout:()=>0}
 for(const [key,value] of Object.entries(globals)){
   const old=Object.getOwnPropertyDescriptor(globalThis,key)
   Object.defineProperty(globalThis,key,{configurable:true,value})
   t.after(()=>{if(old)Object.defineProperty(globalThis,key,old);else delete globalThis[key]})
 }
 await import('../public/app.js')
 const tick=()=>new Promise(resolve=>setImmediate(resolve))
 await tick()
 const submit=(form,fields)=>handlers.submit({preventDefault(){},target:{dataset:{form},
   matches:()=>true,querySelector:()=>submitButton,fields,isConnected:true}})
 await submit('addSource',{file:{size:0}})
 assert.match(error.textContent,/contains data/)
 const pending=submit('addSource',{text:'First'})
 await submit('addSource',{text:'Second'})
 assert.equal(uploads,1)
 assert.equal(elements['#ingestion'].hidden,false)
 const nav={dataset:{action:'nav',arg:'chat',id:1},matches:()=>false}
 handlers.click({target:{closest:()=>nav}})
 await tick()
 assert.match(elements['#content'].innerHTML,/Chat with Test/)
 upload.resolve(ok({...data,chats:[]}))
 await pending
 assert.equal(elements['#ingestion'].hidden,true)
 assert.match(elements['#content'].innerHTML,/Chat with Test/)
 submit('send',{content:input.value})
 await tick()
 assert.equal(input.value,'Hello')
 assert.equal(input.readOnly,false)
 submit('send',{content:input.value})
 await tick()
 assert.equal(sends.length,2)
 assert.match(sends[0].requestId,/^[0-9a-f]{32}$/)
 assert.equal(sends[0].requestId,sends[1].requestId)
 assert.equal(sends[1].activeChat,1)
 input.value='Second message'
 elements['#provider'].value='groq'
 submit('send',{content:input.value})
 await tick()
 assert.match(toast.textContent,/Confirm sharing/)
 assert.equal(input.value,'Second message')
})
