// Run with node --test tests/ui.test.mjs (Node 22.7 or newer).
import { test } from 'node:test'
import assert from 'node:assert/strict'
import {
  attr, btn, canSend, chatTitle, esc, filterProfiles, portrait, chatProvider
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
