import {chatProvider, esc as h, icon, attr, btn, tool, labels, portrait, filterProfiles, canSend, chatTitle, expiry, historyPage,
        chunkSize, fileSize, uploadLimits, checkFile, verifyPrefix, uploadPending, sourceStatus} from './view.js'

const $=s=>document.querySelector(s)
const root=$('#app'), modal=$('#modal'), toast=$('#toast')
const brand='<div class="brand"><img src="/mark.svg" width="39" height="39" alt="">Chhal AI</div>'
const pages={discover:'Discover',profiles:'My profiles',chats:'Chats',requests:'Access requests'}
const busy={saveGroqKey:'Validating…',testGroqKey:'Testing…',suggest:'Analyzing the sources…',newChat:'Starting chat…',save:'Saving…'}
let state={email:null}, page='discover', id=0, auth='login', working=false, noticeTimer, nameTimer
let retryTurn=null
const transfers=new Map()
const profile=i=>state.profiles.find(p=>p.id===i)
const chat=i=>state.chats.find(c=>c.id===i)
const chats=()=>state.chats.slice().reverse()
const owned=()=>state.profiles.filter(p=>p.owner&&!p.deleted)
const pending=()=>owned().reduce((n,p)=>n+p.requests.length,0)
function notify(message,error=false){
 clearTimeout(noticeTimer)
 toast.className=error?'error':''
 toast.textContent=message
 noticeTimer=setTimeout(()=>toast.textContent='',error?8200:4200)
}
async function api(action,body={},chunk=null){
 const account=state.email
 let res
 try {
   const headers=chunk?{'Content-Type':'application/octet-stream','X-Profile':String(body.id),
     'X-Job':body.job,'X-Offset':String(body.offset)}:{'Content-Type':'application/json'}
   const payload=chunk||JSON.stringify({activeChat:page==='chat'?id:0,...body,expectedEmail:action==='state'&&!state.email?undefined:state.email})
   res=await fetch('/api/'+action,{method:'POST',headers,body:payload})
 } catch { throw Error('Cannot reach Chhal AI. Check that the local server is running.') }
 const data=await res.json().catch(()=>({error:'Unexpected server response. Try again.'}))
 if(!res.ok || data.error){
   if(res.status===401 && account && account===state.email) signedOut()
   if(data.deleted){auth='recover'; render()}
   throw Object.assign(Error(data.error || 'Could not complete this action.'),{status:res.status})
 }
 return data
}
function signedOut(){
 clearTimeout(nameTimer)
 for(const transfer of transfers.values())clearTimeout(transfer.timer)
 transfers.clear()
 retryTurn=null
 modal.replaceChildren()
 toast.textContent=''
 state={email:null}; auth='login'; go('discover',0,true)
}
function go(next,i=0,replace=false){
 if(retryTurn&&(next!=='chat'||retryTurn.id!==i||chat(i)?.messages.some(m=>m.requestId===retryTurn.requestId)))retryTurn=null
 modal.close(); page=next; id=i
 history[replace?'replaceState':'pushState']({page,id},'',location.pathname)
 render(); window.scrollTo(0,0)
}
window.onpopstate=ev=>{
 if (working) return
 const prev=ev.state||{}
 if(prev.page==='chat'&&state.email){
   return task('nav',null,async()=>{
     state=await api('state',{activeChat:prev.id})
     go('chat',prev.id,true)
   })
 }
 go(prev.page||'discover',prev.id||0,true)
}
const submit=(label,glyph='')=>'<button class="primary" type="submit">'+icon(glyph)+h(label)+'</button>'
const empty=(text,extra='')=>'<div class="empty">'+h(text)+extra+'</div>'
const heading=(title,buttons='')=>'<div class="line spread heading"><h1>'+h(title)+'</h1>'+buttons+'</div>'
const back=(title,next,i)=>btn(title,'nav',i,'back','link',next)
const at=p=>'<span class="muted">@'+h(p.name)+'</span>'
const date=s=>new Date(s*1000).toLocaleDateString('en',{dateStyle:'medium'})

function signIn(){
 const title={login:'Welcome back',signup:'Create account',recover:'Restore account'}[auth]
 const note={login:'Ask a question, check the source, or build a private profile from your notes.',signup:'Create a local account to explore personalities and build your own.',recover:'Sign in within 30 days of deletion. You can then restore eligible profiles separately.'}[auth]
 document.title=title+' · Chhal AI'
 root.innerHTML=`<main class="auth">
  <section class="signin">${brand}
   <div class="auth-body stack">
    <div><h1>${title}</h1><p>${note}</p></div>
    <form data-form="${auth}" class="stack">
     <label>Email address<input type="email" name="email" autocomplete="email" required maxlength="254" placeholder="you@example.com"></label>
     <label>Password<span class="field"><input type="password" name="password" autocomplete="${auth==='signup'?'new':'current'}-password" required minlength="8" maxlength="256" placeholder="${auth==='signup'?'At least 8 characters':'Enter your password'}">${tool('Show password','password',0,'eye')}</span></label>
     <button type="submit" class="primary">${auth==='login'?'Sign in':title}${icon('arrow')}</button>
    </form>
    ${auth==='login'?`<div class="center">New to Chhal AI? ${btn('Create account','auth',0,'','link','signup')}</div>${btn('Restore deleted account','auth',0,'','quiet','recover')}`:btn('Back to sign in','auth',0,'back','link center','login')}
   </div>
   <div><a class="guide-link" href="/guide/index.html" target="_blank" rel="noopener">See how Chhal AI works ↗</a>
   <small class="line">${icon('lock')} Chats are saved locally. Cloud models are optional.</small></div>
  </section>
  <section class="story"><div class="orbit" aria-hidden="true">
   <img src="/portraits/jobs.png" alt=""><img src="/portraits/rick.jpg" alt=""><img src="/portraits/kishimoto.jpg" alt=""><img src="/portraits/gandhi.jpg" alt="">
   <span>✦</span><span>✦</span></div>
   <div><h2>A conversation<br><i>across worlds.</i></h2>
   <p>Explore AI simulations inspired by the voices of inventors, artists, leaders and fictional minds.</p></div>
  </section>
 </main>`
}
function chatLink(c){
 return `<button class="recent ${page==='chat'&&c.id===id?'selected':''}" ${attr('nav',c.id,'chat')}>${portrait(profile(c.profile)||c)}<span class="clip">${h(c.name)}<small class="clip">${h(chatTitle(c))}</small></span></button>`
}
function shell(){
 const count=pending()
 root.innerHTML=`<header>${tool('Open menu','menu',0,'menu')}${brand}</header>
 <button id="shade" aria-label="Close menu" ${attr('closeMenu')}></button>
 <aside><div class="line spread">${brand}${tool('Close menu','closeMenu',0,'close')}</div>
 ${btn('Create profile','nav',0,'plus','primary','edit')}
 <div id="ingestion" hidden></div>
 <nav>${Object.entries(pages).map(([key,text])=>`<button ${attr('nav',0,key)} ${page===key?'aria-current="page"':''}>${icon(key)}${text}${key==='requests'&&count?`<span class="count">${count}</span>`:''}</button>`).join('')}</nav>
 <div class="recents"><div class="overline">Recent chats</div>
 ${chats().slice(0,8).map(chatLink).join('')||'<small>No conversations yet.</small>'}</div>
 <button class="account" ${attr('nav',0,'account')}>${portrait({name:state.email})}<span class="clip">${h(state.email)}<small>Account settings</small></span>${icon('settings')}</button>
 </aside>
 <main><div id="content"></div></main>`
}
function render(){
 document.body.classList.remove('open')
 if(!state.email) return signIn()
 shell()
 for(const p of owned()){
   if(uploadPending(p.ingestion)&&!transfers.has(p.id)){
     const transfer={id:p.id,info:p.ingestion}
     transfers.set(p.id,transfer)
     monitor(transfer)
   }
 }
 updateIngestion()
 const p=profile(id)
 const views={
   discover:discover,profiles:myProfiles,requests:accessRequests,
   chats:()=>heading('Chats')+chatList(chats()),account:accountSettings,deleted:deletedProfiles,
   edit:()=>!id||p?.owner&&!p.deleted?editProfile(p):null,
   profile:()=>p&&!p.deleted?profilePage(p):null,
   knowledge:()=>p&&p.access&&!p.deleted&&(p.owner||p.shareSources)?knowledge(p):null,
   chat:()=>chat(id)?conversation(chat(id)):null
 }
 const body=views[page]?.()
 if(!body) return go('discover',0,true)
 $('#content').innerHTML=body
 document.title=($('#content h1')?.textContent||'Chhal AI')+' · Chhal AI'
 if(page==='chat'){
   const log=$('#log'); log.scrollTop=log.scrollHeight
   $('#message')?.focus({preventScroll:true})
 }
}
function cards(profiles){
 return profiles.map(p=>`<button class="card" ${attr('nav',p.id,'profile')}>
   <span class="photo">${portrait(p,'cover')}${p.visibility==='public'?'':'<span class="badge">'+icon('lock')+labels[p.visibility]+'</span>'}</span>
   <span class="card-text"><span class="name">${h(p.display)}</span><span class="summary">${h(p.description||'@'+p.name)}</span>
   <span class="line spread link">${!p.access?p.pending?'Access requested':'Private profile':!p.ready?'Needs knowledge':'View profile'}${icon('arrow')}</span></span></button>`).join('')
}
function discover(){
 const profiles=filterProfiles(state.profiles,'')
 return heading('Discover','<a class="guide-link" href="/guide/index.html" target="_blank" rel="noopener">Try the library handover ↗</a>')+`<p>Chat with a simulation or create a profile from your own sources.</p>
  <label class="search">${icon('search')}<input id="search" type="search" aria-label="Search profiles" placeholder="Search by name, handle or topic"></label>
  <div class="line spread section-title"><h2 id="results">All profiles</h2><span id="count" class="muted">${profiles.length} profiles</span></div>
  <div id="profiles" class="grid">${cards(profiles)||empty('No profiles available yet.')}</div>`
}
function myProfiles(){
 return heading('My profiles',btn('Deleted profiles','nav',0,'deleted','','deleted'))+
   (owned().length?'<div class="grid space">'+cards(owned())+'</div>':empty('Build your first personality from your own source material.',btn('Create profile','nav',0,'plus','primary','edit')))
}
function deletedProfiles(){
 return back('My profiles','profiles')+heading('Deleted profiles')+
   (state.profiles.filter(p=>p.owner&&p.deleted).map(p=>`<div class="row">${portrait(p)}<div class="fill">${h(p.display)}<small>Restore by ${expiry(p.deleted)}</small></div>${btn('Restore','restore',p.id,'restore')}</div>`).join('')||empty('No profiles in the 30-day recovery window.'))
}
function chatList(list){
 return list.map(c=>`<div class="row">${chatLink(c)}${tool('Delete chat','deleteChat',c.id,'deleted')}</div>`).join('')||empty('No conversations yet.')
}
function accessBlock(p){
 const list=(emails,request)=>emails.map(email=>`<div class="row wrap"><span class="fill">${h(email)}</span>
 ${request?btn('Approve','grant',p.id,'check','',email):''}
 ${btn(request?'Deny':'Revoke','deny',p.id,'','danger',email)}</div>`).join('')
 return `<section class="box"><h2>Manage access</h2>
 ${p.requests.length?'<h3>Pending requests</h3>'+list(p.requests,true):''}
 <h3>Approved users</h3>${list(p.grants,false)||'<p>No individual approvals.</p>'}
 ${p.visibility==='public'?'<p>Everyone can chat with this public profile. Individual approvals take effect when it becomes private.</p>':
 `<form class="line wrap space" data-form="grant" data-id="${p.id}"><input type="email" name="email" class="fill" required placeholder="Account email" aria-label="Account email">${submit('Grant access')}</form>`}</section>`
}
function accessRequests(){
 return heading('Access requests')+(owned().filter(p=>p.requests.length).map(p=>`<h2 class="space">${h(p.display)}</h2>${accessBlock(p)}`).join('')||empty('No pending requests. Manage approved users on each profile.'))
}
function profilePage(p){
 const action=!p.access?p.pending?'Access requested':btn('Request access','request',id,'lock','primary'):p.ready?btn('New chat','newChat',id,'plus','primary'):''
 return back(p.owner?'My profiles':'Discover',p.owner?'profiles':'discover')+`
  <div class="profile">${portrait(p,'portrait')}<div class="fill">
   <div class="overline">${labels[p.visibility]} · AI simulation</div>
   <h1>${h(p.display)}</h1>${at(p)}
   <p class="pre">${h(p.description)}</p>${p.sample?'<small><a href="/portraits/credits.html" target="_blank" rel="noopener">Photo credits</a></small>':""}
   <div class="line wrap">${action}
   ${p.owner?btn('Edit profile','nav',id,'edit','','edit'):''}
   ${p.access&&(p.owner||p.shareSources)?btn('Knowledge','nav',id,'knowledge','','knowledge'):''}</div>
   ${p.owner?'<small class="space">Created '+date(p.created)+' · Updated '+date(p.updated)+'</small>':''}
  </div></div>
  ${p.access&&!p.ready?'<p class="notice">This profile has insufficient context to simulate the personality reliably. '+(p.owner?'Add more relevant knowledge to enable chat.':'The owner needs to add more relevant knowledge.')+'</p>':''}
  <h2 class="space">Chats with ${h(p.display)}</h2>${chatList(chats().filter(c=>c.profile===id))}
  ${p.owner?accessBlock(p)+btn('Delete profile','deleteProfile',p.id,'deleted','danger space'):''}`
}
function accountSettings(){
 return heading('Account settings')+`<section class="box stack"><h2>${h(state.email)}</h2><p>This account is local to this device. Your email address is your sign-in name and is not verified.</p>
 <div>${btn('Sign out','logout',0,'logout')}</div></section>
 <section class="box stack"><h2>AI providers · Groq</h2>
 <strong>${state.groqReady?'Personal key saved':'No personal key saved'}</strong>
 <p>Groq chats use your own quota on every profile. Local Qwen works without a key.</p>
 <form class="stack" data-form="saveGroqKey" autocomplete="off">
 <label>${state.groqReady?'Replacement':'Personal'} Groq API key<input type="password" name="apiKey" autocomplete="off" spellcheck="false" maxlength="512" required></label>
 <small>Sent to Groq for validation and encrypted locally under this Windows login. A failed update leaves the saved key unchanged. <a href="https://console.groq.com/keys" target="_blank" rel="noopener noreferrer">Manage keys at Groq</a></small>
 <div>${submit(state.groqReady?'Validate and replace':'Validate and save')}</div></form>
 ${state.groqReady?`<div class="line wrap"><form data-form="testGroqKey">${submit('Test saved key')}</form>
 <form data-form="removeGroqKey"><button type="submit" class="danger">Remove key</button></form></div>
 <small>Removing the key pauses Groq chats. Revoke the key separately at Groq if needed.</small>`:''}
 </section>
 <section class="box stack"><h2>Delete account</h2>
 <p>Deletion signs you out immediately. You can restore this account with your password for 30 days. Profiles keep their own restoration deadlines.</p>
 <div>${owned().length?'Delete your active profiles first. '+btn('My profiles','nav',0,'profiles','link','profiles'):btn('Delete account','deleteAccount',0,'deleted','danger')}</div></section>`
}
function editProfile(p){
 return back(p?p.display:'My profiles',p?'profile':'profiles',id)+heading(p?'Edit profile':'Create profile')+`
 <form class="stack box" data-form="save">
 <div class="line">${portrait(p||{display:'?'},'avatar preview')}
 <label class="fill">Profile picture<input name="picture" type="file" accept="image/png,image/jpeg,image/webp"><small>Optional · PNG, JPEG or WebP up to 2 MB</small></label>
 ${p?.picture?btn('Remove','noPic',0,'','quiet'):''}</div>
 <div class="pair"><label>Display name<input name="display" value="${h(p?.display)}" required maxlength="80" placeholder="e.g. Ananya Rao"></label>
 <label>Unique profile name<input name="name" value="${h(p?.name)}" required pattern="[a-zA-Z0-9_.\\-]{3,40}" minlength="3" maxlength="40" placeholder="e.g. ananya.rao"><small id="availability" role="status">3–40 letters, numbers, periods, hyphens or underscores.</small></label></div>
 <label>Description<textarea name="description" maxlength="2000" placeholder="Who does this profile represent?">${h(p?.description)}</textarea></label>
 <label>Personality and style<textarea name="style" maxlength="2000" rows="4" placeholder="Describe tone, vocabulary, humor and temperament.">${h(p?.style)}</textarea>
 <small>Style shapes how replies sound. Add factual material in Knowledge after saving.</small></label>
 ${p?.ready?btn('Suggest style from knowledge','suggest',id,'spark','link'):''}
 <label>Visibility<select name="visibility">${Object.entries(labels).map(([k,v])=>`<option value="${k}" ${(p?.visibility||'hidden')===k?'selected':''}>${v}</option>`).join('')}</select></label>
 <small id="visibility">${visibilityHint(p?.visibility||'hidden')}</small>
 <label>Groq access<select name="cloudPolicy">
 <option value="owner">Only me</option>
 <option value="all" ${p?.cloudPolicy==='all'?'selected':''}>Everyone with chat access</option>
 <option value="local" ${p?.cloudPolicy==='local'?'selected':''}>Local only · Disable Groq</option>
 </select></label>
 <small>Groq can receive the profile name, style and relevant excerpts even when full text sharing is off. Each participant must consent. Restricting access pauses affected Groq chats.</small>
 <label class="check"><input type="checkbox" name="shareSources" ${p?.shareSources?'checked':''}>Let people with chat access read the full extracted source text</label>
 <small>Chat replies can reveal information from all sources, even with full text sharing off.</small>
 <div class="line">${submit(p?'Save changes':'Create and add knowledge')}${btn('Cancel','nav',id,'','quiet',p?'profile':'profiles')}</div>
 </form>`
}
function visibilityHint(k){
 return {public:'Everyone can find and chat with this profile.',visible:'Everyone can find this profile and request permission to chat.',hidden:'Only you and people you approve can find or chat with this profile.'}[k]
}
const current=t=>transfers.get(t.id)===t
const onKnowledge=t=>page==='knowledge'&&id===t.id
function forget(t){
 clearTimeout(t.timer)
 if(current(t))transfers.delete(t.id)
}
function progress(t){
 const job=t.info
 const label=t.message||(job?sourceStatus(job):'Preparing source…')
 const max=job?.status==='uploading'?job.size:job?.total
 const value=job?.status==='uploading'?job.offset:job?.done
 return '<strong role="status">'+h(label)+'</strong><progress aria-label="Source progress" '+
   (max?'max="'+Number(max)+'" value="'+Number(value||0)+'"':'')+'></progress>'
}
function sourcePanel(p){
 const t=transfers.get(p.id)
 if(!t)return p.ingestion?'<p class="notice" id="source-progress" role="status">'+h(sourceStatus(p.ingestion))+'</p>':''
 const resume=t.info?.status==='uploading'&&!t.sending
 return '<section id="source-progress" class="indexing"><div class="upload-meter">'+progress(t)+'</div>'+
   (resume?'<p>'+h(t.info.fileName)+' · Select the same file to continue. Unfinished uploads expire after seven days.</p>':'')+
   '<div class="line wrap">'+(resume?btn('Resume upload','resumeUpload',p.id,'','primary'):'')+
   (t.info?.job?btn('Cancel upload','cancelUpload',p.id,'','danger'):'')+'</div></section>'
}
function updateIngestion(){
 const panel=$('#ingestion')
 if(panel){
   panel.hidden=!transfers.size
   panel.innerHTML=Array.from(transfers.values(),t=>
     '<button type="button" class="upload-link" '+attr('nav',t.id,'knowledge')+'>'+
     '<span class="clip">'+h(profile(t.id)?.display||'Knowledge')+'</span>'+
     '<small>'+h(t.message||(t.info?sourceStatus(t.info):'Preparing source…'))+'</small></button>').join('')
 }
 const active=transfers.get(id)
 if(active&&page==='knowledge'){
   const meter=$('#source-progress .upload-meter')
   if(meter)meter.innerHTML=progress(active)
 }
 for(const t of transfers.values()){
   if(t.form?.isConnected&&modal.open){
     const meter=modal.querySelector('.upload-meter')
     if(meter)meter.innerHTML=progress(t)
     const cancel=modal.querySelector('[data-action=cancelUpload]')
     if(cancel)cancel.hidden=!t.info?.job
     const hint=modal.querySelector('.upload-hint')
     if(hint)hint.textContent=t.sending?
       'Keep this tab open during transfer. If interrupted, reselect the same file in Knowledge to resume.':
       'Indexing continues on this computer. You can close the tab and check Knowledge later.'
   }
 }
}
function reportError(form,message){
 if(form?.isConnected&&modal.open){
   form.hidden=false
   modal.querySelector('.indexing').hidden=true
   const error=modal.querySelector('.dialog-error')
   error.textContent=message
   error.scrollIntoView({block:'nearest'})
 }else notify(message,true)
}
function detach(t){
 forget(t)
 if(t.form?.isConnected&&modal.open)modal.close()
 const p=profile(t.id)
 if(p)p.ingestion=null
 if(onKnowledge(t))render()
 else updateIngestion()
}
async function cancelUpload(pid){
 const t=transfers.get(pid)
 if(!t?.info?.job||t.stopping||!window.confirm('Cancel this upload and discard its unfinished work? Existing sources will stay unchanged.'))return
 t.stopping=true
 t.message='Cancelling…'
 updateIngestion()
 try{
   await api('cancelUpload',{id:pid,job:t.info.job})
   if(current(t))detach(t)
 }catch(e){
   if(!current(t))return
   // Retire this sender even if cancellation lost its acknowledgement.
   // A delayed chunk must not revive it while the user tries to resume.
   forget(t)
   const observer={id:pid,info:t.info}
   transfers.set(pid,observer)
   if(t.form?.isConnected&&modal.open)modal.close()
   if(onKnowledge(t))render()
   else updateIngestion()
   notify(e.message,true)
   monitor(observer)
 }
}
// Only merge the finished profile. A delayed response must not replace a chat or its draft.
function monitor(t){
 clearTimeout(t.timer)
 t.timer=setTimeout(async()=>{
   if(!current(t)||t.stopping)return
   try{
     const {ingestion:job}=await api('ingestionStatus',{id:t.id})
     if(!current(t)||t.stopping)return
     if(uploadPending(job)&&job.job===t.info.job){
       const changed=t.info.status!==job.status
       t.info=job
       t.message=''
       if(changed&&onKnowledge(t))render()
       else updateIngestion()
       return monitor(t)
     }
     const {profiles}=await api('state',{activeChat:0})
     if(!current(t)||t.stopping)return
     if(working)return monitor(t)
     const updated=profiles.find(p=>p.id===t.id)
     if(updated)state.profiles=state.profiles.map(p=>p.id===t.id?updated:p)
     const same=job&&(!job.job||job.job===t.info.job)
     const failure=same&&['failed','interrupted'].includes(job.status)
     forget(t)
     if(failure&&t.form?.dataset.form==='addSource')reportError(t.form,sourceStatus(job))
     else{
       if(t.form?.isConnected&&modal.open)modal.close()
       if(failure)notify(sourceStatus(job),true)
       else if(same&&job.status==='indexed'&&t.form)notify('Source indexed.')
     }
     if(['profile','knowledge'].includes(page)&&id===t.id)render()
     else updateIngestion()
   }catch(e){
     if(!current(t)||t.stopping)return
     if(e.status===403||e.status===404)return detach(t)
     t.message='Waiting to reconnect…'
     updateIngestion()
     monitor(t)
   }
 },t.message?5000:t.info.status==='uploading'?(onKnowledge(t)?3000:15000):1500)
}
function knowledge(p){
 return back(p.display,'profile',id)+heading('Knowledge',p.owner&&!transfers.has(p.id)?btn('Add source','addSource',0,'plus','primary'):'')+`
 ${p.owner?sourcePanel(p):''}
 <p>${h(p.display)} · ${p.ready?'Ready to chat':'Needs more knowledge'}</p>
 ${p.sample&&['rick','kishimoto'].includes(p.name)?'<p>Episode data adapted from <a href="https://www.tvmaze.com/" target="_blank" rel="noopener">TVmaze</a> under <a href="https://creativecommons.org/licenses/by-sa/4.0/" target="_blank" rel="noopener">CC BY-SA 4.0</a>. Ask for a series and episode number to look up its title or air date.</p>':''}
 ${p.owner?'<p class="notice">'+(p.ready?'Indexed sources are available for the next relevant question, even in existing chats. Earlier replies stay unchanged.':'Add at least 30 usable words including 12 distinct content words to enable chat.')+' Review the suggested voice in Edit profile.</p><div class="line wrap">'+btn('Edit profile','nav',id,'edit','','edit')+(p.ready?btn('New chat','newChat',id,'plus','primary'):'')+'</div>':''}
 <h2 class="space">Sources</h2>
 ${p.sources.map(s=>`<div class="row wrap">${icon('file')}<div class="fill">${h(s.name)}<small>${h(s.provenance)}</small><small class="green">Indexed</small></div>
 <div class="line wrap">${btn('Read','readSource',s.id)}${p.owner&&!transfers.has(p.id)?btn('Replace','addSource',s.id)+tool('Remove source','removeSource',s.id,'deleted'):''}</div></div>`).join('')||empty('No sources yet.')}`
}
async function readSource(sourceId,number=1){
 const source=profile(id).sources.find(s=>s.id===sourceId)
 const limit=32768,offset=(number-1)*limit
 const paging=modal.open
 const {text,total}=await api('readSource',{id,source:sourceId,limit,offset})
 if(paging&&!modal.open)return
 const pages=Math.ceil(total/limit)
 const controls=pages>1?`<form class="source-pages line wrap" data-form="sourcePage" data-id="${sourceId}">
   ${number>1?btn('Previous','readSource',sourceId,'back','quiet',number-1):''}
   <label class="line">Page <input name="number" type="number" value="${number}" min="1" max="${pages}" required> of ${pages}</label>
   ${submit('Go')}
   ${number<pages?btn('Next','readSource',sourceId,'arrow','quiet',number+1):''}
 </form>`:''
 show(source.name,'<small>'+h(source.provenance)+'</small>'+controls+
   '<div class="pre space source-body" tabindex="0">'+h(text)+'</div>')
 modal.scrollTop=0
 if(paging)modal.querySelector('.source-body').focus({preventScroll:true})
}
function addSource(source){
 if(transfers.has(id))return notify('A source is already processing. Wait for it to finish before adding another.',true)
 show(source?'Replace source':'Add source',`<form class="stack" data-form="addSource" data-id="${source}">
 <label>Format<select name="format"><option value="file">Upload document or recording</option><option value="text">Paste text</option><option value="url">Web page or YouTube video</option></select></label>
 <div id="source-input">${sourceInput('file')}</div>
 <label>Source name<input name="name" required maxlength="255" placeholder="Short label for citations"></label>
 <label>Provenance<input name="provenance" required maxlength="2048" placeholder="Author, origin and permission or license"></label>
 <label class="check"><input type="checkbox" name="permission" required>I have permission to use this material for this profile.</label>
 ${source?'<small>Replacing this source leaves previous messages unchanged.</small>':''}
 ${submit(source?'Replace and index':'Add and index')}</form>
 ${uploadDialog()}`)
}
function uploadDialog(){
 return '<div class="indexing" hidden><div class="upload-meter"></div><p class="upload-hint"></p><div class="line wrap">'+
   btn('Continue browsing','close')+btn('Cancel upload','cancelUpload',id,'','danger')+'</div></div>'
}
function resumeUpload(){
 const t=transfers.get(id)
 if(t?.info?.status!=='uploading'||t.sending)return
 show('Resume upload','<form class="stack" data-form="resumeUpload" data-id="'+id+'"><p>'+
   h(t.info.fileName)+' · '+h(sourceStatus(t.info))+'</p><label>Original file<input type="file" name="file" required>'+
   '<small>Chhal will check the saved portion before sending the rest.</small></label>'+submit('Verify and resume')+'</form>'+uploadDialog())
}
async function sendFile(t,file,hashes){
 const job=t.info
 const ref={id:t.id,job:job.job}
 const running=()=>current(t)&&!t.stopping
 if(t.resuming){
   const verified=await verifyPrefix(file,job,hashes,checked=>{
     if(!running())return false
     t.message='Verifying '+fileSize(checked)+' of '+fileSize(job.offset)
     updateIngestion()
     return true
   })
   if(!verified)return
   t.message=''
 }
 while(running()&&t.info.offset<file.size){
   const offset=t.info.offset
   const chunk=file.slice(offset,offset+chunkSize)
   const reply=await api('uploadChunk',{...ref,offset},chunk)
   if(!running())return
   if(reply.ingestion?.offset!==offset+chunk.size)throw Error('Upload progress changed. Reopen Knowledge to resume.')
   t.info=reply.ingestion
   updateIngestion()
 }
 if(running()){
   const result=await api('finishUpload',ref)
   if(running())t.info=result.ingestion
 }
}
async function indexSource(form,fields,replace){
 const resume=form.dataset.form==='resumeUpload'
 const previous=transfers.get(id)
 if(working||(previous&&(!resume||previous.sending)))return
 if(resume&&previous?.info?.status!=='uploading')return modal.close()
 if(!resume&&replace&&!window.confirm('Replace this source and remove its previous original file once indexing succeeds?'))return
 const file=fields.file
 try{
   if(file)checkFile(file,previous?.info)
 }catch(e){return reportError(form,e.message)}
 if(previous)forget(previous)
 const t={id,form,sending:!!file,resuming:resume,info:previous?.info}
 transfers.set(id,t)
 form.hidden=true
 modal.querySelector('.indexing').hidden=false
 modal.querySelector('.dialog-error').textContent=''
 updateIngestion()
 try{
   delete fields.file
   fields.permission=true
   fields.id=t.id
   if(replace&&!resume)fields.replace=replace
   if(file)Object.assign(fields,{fileName:file.name,size:file.size,lastModified:file.lastModified})
   const result=resume?await api('resumeUpload',{id:t.id,job:t.info.job}):await api('startUpload',fields)
   if(!current(t)||t.stopping)return
   t.info=result.ingestion
   if(onKnowledge(t))render()
   else updateIngestion()
   if(file)await sendFile(t,file,result.hashes)
   if(!current(t)||t.stopping)return
   t.sending=false
   updateIngestion()
   monitor(t)
 }catch(e){
   if(!current(t)||t.stopping)return
   forget(t)
   if(t.info?.status==='uploading'){
     // Keep the server offset authoritative even if a chunk acknowledgement was lost.
     const observer={id:t.id,info:t.info}
     transfers.set(t.id,observer)
     monitor(observer)
     if(onKnowledge(t))render()
     if(!resume&&form.isConnected&&modal.open){
       resumeUpload()
       form=modal.querySelector('form')
     }
   }else if(onKnowledge(t))render()
   updateIngestion()
   reportError(form,e.message)
 }
}
function sourceInput(t){
 return {file:'<label>File<input type="file" name="file" accept="'+Object.keys(uploadLimits).map(ext=>'.'+ext).join(',')+'" required><small>TXT or Markdown 25 MiB · DOCX 50 MiB · PDF 100 MiB<br>MP3, WAV or M4A 500 MiB · MP4, MOV, MKV or WebM 2 GiB<br>Recordings can be up to four hours long. Original files stay on this computer until replaced or removed.</small></label>',
 text:'<label>Knowledge text<textarea name="text" required rows="6" maxlength="1000000"></textarea></label>',
 url:'<label>Public URL<input name="url" type="url" required maxlength="2048" placeholder="https://…"><small>Public HTTPS pages or YouTube links. English captions first, then local speech recognition. Processing may take several minutes. Check progress in Knowledge.</small></label>'}[t]
}
const models={
 local:'Local · Qwen',
 groq:'Groq · GPT-OSS 20B',
 groq120:'Groq · GPT-OSS 120B',
 groqQwen:'Groq · Qwen 3.8 27B',
 groqAllam:'Groq · ALLaM 2 7B'
}
function citation(value){
 const url=value.match(/https:\/\/[^\s]+$/)?.[0]
 if(!url) return '<p>'+h(value)+'</p>'
 return '<p><a href="'+h(url)+'" target="_blank" rel="noopener noreferrer">'+h(value.slice(0,-url.length).replace(/ · $/,'')||url)+'</a></p>'
}
function message(m,p){
 if(m.role==='user') return '<div class="question pre">'+h(m.content)+'</div>'
 const mode={general:'General knowledge · Model answer, unverified',social:'Casual conversation',grounded:'Source-based',interpretation:'Interpretation',unknown:'Limited evidence',excerpt:'Source excerpt'}[m.mode]||'AI simulation'
 const timing=Number.isFinite(m.seconds)?' · '+(m.calls?h(models[m.provider]||models.local):'No model call')+' · '+(m.seconds<0.01?'&lt;0.01':m.seconds.toFixed(2))+'s':''
 return `<div class="answer">${portrait(p)}<div class="fill"><small>${mode}${timing}</small><div class="pre">${h(m.content)}</div>
 ${m.citations?.length?`<details><summary>Sources (${m.citations.length})</summary>${m.citations.map(citation).join('')}</details>`:''}</div></div>`
}
function transcript(c,p,end){
 const {earlier:offset,items}=historyPage(c.messages,end)
 const earlier=c.earlier??offset
 return (earlier?btn('Show earlier messages ('+earlier+')','earlier',earlier,'','earlier'):'')+
   items.map(m=>message(m,p)).join('')
}
function conversation(c){
 const p=profile(c.profile), ok=canSend(p)
 const provider=chatProvider(c,p,state.groqReady)
 const cloud=provider!=='local'
 const blocked=cloud&&(!p?.cloudAllowed||!state.groqReady)
 const reason=!p?.cloudAllowed?'Restricted by profile owner':'Personal key required'
 const picker=c.messages.length?`<small>${h(models[provider])} · Start a new chat to switch</small>`:
 `<label class="line">Model <select id="provider" aria-label="Chat model">${Object.entries(models).map(([key,label])=>{
   const disabled=key!=='local'&&(!p?.cloudAllowed||!state.groqReady)
   return `<option value="${key}" ${key===provider?'selected':''} ${disabled?'disabled':''}>${h(label)}${disabled?' ('+reason+')':''}</option>`
 }).join('')}</select></label>`
 return `<div class="conversation"><div class="line top">${portrait(p||c)}<div class="fill"><h1 class="clip">${h(c.name)}</h1><small>AI simulation</small></div>
 ${p&&!p.deleted?btn('View profile','nav',p.id,'','quiet','profile'):''}
 ${ok?tool('New chat','newChat',p.id,'plus'):''}${tool('Delete chat','deleteChat',c.id,'deleted')}</div>
 ${ok?`<div class="provider">${picker}${p.cloudAllowed&&!state.groqReady?btn('Add key in Account settings','nav',0,'','link','account'):''}${blocked?'<small>'+reason+'. Start a new local chat to continue.</small>':''}<label class="check" id="cloudNote" ${cloud&&!blocked?'':'hidden'}><input type="checkbox" id="consent" ${cloud&&c.messages.length?'checked':''}>I agree to send prompts, selected chat context, profile name, style and relevant knowledge excerpts to Groq for this chat. Avoid personal details.</label></div>`:''}
 <div id="log" role="log" aria-label="Conversation" tabindex="0"><div class="transcript">${c.messages.length?transcript(c,p):
 `<div class="welcome">${portrait(p||c,'avatar preview')}<h2>Chat with ${h(c.name)}</h2><p>Say hello or ask a question. Profile facts use sources. General model explanations are labeled.</p>
 ${ok?(p.questions||[]).map(q=>btn(q,'question',0,'chats','',q)).join(''):''}</div>`}</div></div>
 ${ok&&!blocked?`<form class="compose" data-form="send"><textarea id="message" rows="2" name="content" maxlength="4000" required placeholder="Message ${h(c.name)}" aria-label="Message"></textarea><button class="primary" aria-label="Send message" type="submit">${icon('send')}</button></form>
 <small class="center">AI-generated replies can contain mistakes. Only this chat’s context is used.</small>`:'<p class="notice">Chat unavailable. You can still read your previous messages.</p>'}</div>`
}
function show(title,html){
 modal.innerHTML=`<div class="line spread"><h2 id="modal-title">${h(title)}</h2>${tool('Close','close',0,'close')}</div>${html}<div class="dialog-error" role="alert"></div>`
 modal.showModal()
}
const confirmations={
 deleteAccount:['Delete account','You will be signed out. Restore within 30 days to keep this account.'],
 deleteProfile:['Delete profile','This profile will disappear immediately. Restore it within 30 days to keep its knowledge. Past chats remain readable.'],
 deleteChat:['Delete chat','All messages in this chat will be permanently deleted.'],
 removeSource:['Remove source','Future answers will no longer use this source. Earlier messages will remain unchanged.']
}
function confirmAction(action,i){
 const [title,note]=confirmations[action]
 show(title,`<form class="stack" data-form="${action}" data-id="${i}"><p>${note}</p>
 ${action==='deleteAccount'?'<label>Confirm password<input type="password" name="password" required autocomplete="current-password"></label>':''}
 <div class="line"><button type="submit" class="danger">${title}</button>${btn('Cancel','close')}</div></form>`)
}
async function task(action,node,fn){
 if(working)return
 working=true
 const draft=action==='send'?$('#message').value:null
 const button=node?.matches('form')?node.querySelector('button[type=submit]'):node
 const original=button?.innerHTML
 const box=modal.open?$('.dialog-error'):null
 if(box)box.textContent=''
 if(button){button.disabled=true;if(busy[action])button.textContent=busy[action]}
 const started=Date.now()
 const timer=action==='send'?setInterval(()=>{
   const pending=$('#provisional .thinking')
   if(pending)pending.textContent=(node.dataset.cloud==='true'?'Waiting for Groq':'Composing locally')+' · '+ Math.floor((Date.now()-started)/1000)+'s elapsed'
 },1000):null
 try{await fn()}
 catch(e){
   if(box&&modal.open) box.textContent=e.message
   else notify(e.message,true)
   if(page==='chat'&&action==='send'){
     $('#provisional')?.remove()
     if($('.welcome'))$('.welcome').hidden=false
     if($('#message')){
       $('#message').readOnly=false
       $('#message').value=draft
       $('#message').focus()
     }
     if ([403,409].includes(e.status)||/insufficient knowledge/i.test(e.message)){
       try{
         await refresh()
         if($('#message'))$('#message').value=draft
       }catch(err){notify(err.message,true)}
     }
   }
 } finally {
   clearInterval(timer)
   if(action==='send'&&$('#provider'))$('#provider').disabled=false
   if(button){button.disabled=false;button.innerHTML=original}
   working=false
 }
}
async function refresh(){
 const data=await api('state')
 state=data
 if(retryTurn&&chat(retryTurn.id)?.messages.some(m=>m.requestId===retryTurn.requestId))retryTurn=null
 render()
}
document.addEventListener('click',ev=>{
 const node=ev.target.closest('[data-action]')
 if(!node||working)return
 const {action,arg}=node.dataset, i=Number(node.dataset.id)
 switch(action){
 case 'retry':return start()
 case 'earlier':{
   return task(action,node,async()=>{
     const log=$('#log'), c=chat(id)
     const segment=await api('chatPage',{id,before:i})
     const oldHeight=log.scrollHeight
     node.outerHTML=transcript(segment,profile(c.profile))
     log.scrollTop+=log.scrollHeight-oldHeight
     log.focus({preventScroll:true})
   })
 }
 case 'deny':{
   const verb=profile(i).requests.includes(arg)?'Deny the access request from ':'Revoke individual access for '
   if(!window.confirm(verb+arg+'?'))return
   break
 }
 case 'close':return modal.close()
 case 'menu':return document.body.classList.add('open')
 case 'closeMenu':return document.body.classList.remove('open')
 case 'password':{
   const input=node.previousElementSibling
   input.type=input.type==='password'?'text':'password'
   node.title=input.type==='password'?'Show password':'Hide password'
   node.setAttribute('aria-label',node.title); return
 }
 case 'auth':auth=arg; return render()
 case 'question':$('#message').value=arg; $('#message').focus(); return
 case 'noPic':{
   const field=$('input[name=picture]')
   field.value='';field.dataset.removed='1'
   $('.preview').outerHTML=portrait({display:'?'},'avatar preview'); return
 }
 case 'deleteAccount':case 'deleteChat':case 'deleteProfile':case 'removeSource':return confirmAction(action,i)
 case 'addSource':return addSource(i)
 case 'resumeUpload':return resumeUpload()
 case 'cancelUpload':return cancelUpload(i)
 }
 task(action,node,async()=>{
   if(action==='nav'){
     state=await api('state',{activeChat:arg==='chat'?i:0})
     return go(arg,i)
   }
   if(action==='suggest'){
     const result=await api('suggest',{id:i})
     show('Suggested style','<p class="pre">'+h(result.style)+'</p>'+btn('Use this style','useStyle',0,'check','primary',result.style))
     return
   }
   if(action==='useStyle'){
     $('textarea[name=style]').value=arg;modal.close();notify('Save the profile to apply this style.');return
   }
   if(action==='readSource')return readSource(i,Number(arg||1))
   state=await api(action,{id:i,email:arg})
   if(action==='logout')return signedOut()
   if(action==='newChat')return go('chat',chats().find(c=>c.profile===i).id)
   if(action==='restore'){notify('Profile restored.');return go('profile',i)}
   if(action==='request')notify('Access request sent.')
   if(action==='deny'||action==='grant')notify('Access updated.')
   render()
 })
})
const dataURL=file=>new Promise((resolve,reject)=>{
 const reader=new FileReader()
 reader.onload=()=>resolve(reader.result);reader.onerror=()=>reject(Error('Could not read file.'))
 reader.readAsDataURL(file)
})
document.addEventListener('submit',ev=>{
 ev.preventDefault()
 const form=ev.target,action=form.dataset.form,i=Number(form.dataset.id)
 const fields=Object.fromEntries(new FormData(form))
 if(action==='addSource'||action==='resumeUpload')return indexSource(form,fields,i)
 task(action,form,async()=>{
   if(action==='sourcePage')return readSource(i,Number(fields.number))
   let payload=fields
   if(action==='saveGroqKey')form.reset()
   if(action==='removeGroqKey'&&!window.confirm('Remove the saved Groq key from this account?'))return
   if(action==='save'){
     const file=fields.picture
     if(file.size>2097152)throw Error('Use a picture up to 2 MB.')
     fields.picture=file.size?await dataURL(file):form.elements.picture.dataset.removed?'':profile(id)?.picture||''
     fields.shareSources=!!fields.shareSources
     if(id)fields.id=id
   }else if(action==='send'){
     fields.id=id;fields.content=fields.content.trim()
     if(!fields.content)throw Error('Enter a message.')
     fields.provider=$('#provider')?.value||chat(id).messages.at(-1)?.provider||'local'
     fields.cloudConsent=fields.provider!=='local'&&$('#consent')?.checked===true
     if(fields.provider!=='local'&&!fields.cloudConsent)throw Error('Confirm sharing this chat with Groq first.')
     // A dropped HTTP response may hide a turn already committed on the server.
     if(!retryTurn||retryTurn.id!==id||retryTurn.content!==fields.content||retryTurn.provider!==fields.provider){
       retryTurn={id,content:fields.content,provider:fields.provider,requestId:crypto.randomUUID().replaceAll('-','')}
     }
     fields.requestId=retryTurn.requestId
     form.dataset.cloud=String(fields.cloudConsent)
     if($('#provider'))$('#provider').disabled=true
     $('#message').readOnly=true
     $('#message').value=''
     if($('.welcome'))$('.welcome').hidden=true
     $('.transcript').insertAdjacentHTML('beforeend','<div id="provisional"><div class="question pre">'+h(fields.content)+'</div><p class="thinking">Composing a reply…</p></div>')
     $('#log').scrollTop=$('#log').scrollHeight
   }else if(action==='grant'||action==='deleteChat'||action==='deleteProfile')fields.id=i
   else if(action==='removeSource')payload={id,source:i}
   const result=await api(action,payload)
   if(action==='send')retryTurn=null
   state=result; modal.close()
   if(action==='saveGroqKey')notify('Personal Groq key validated and saved.')
   if(action==='testGroqKey')notify('Groq accepted your saved key.')
   if(action==='removeGroqKey')notify('Groq key removed.')
   if(action==='deleteAccount')return signedOut()
   if(['login','signup','recover'].includes(action)){
     auth='login';return go(action==='recover'?'deleted':'discover',0,true)
   }
   if(action==='save'){
     const saved=owned().find(p=>p.name.toLowerCase()===fields.name.trim().toLowerCase())
     notify('Profile saved.')
     return go(id?'profile':'knowledge',saved.id,true)
   }
   if(action==='deleteProfile'){notify('Profile deleted. You can restore it for 30 days.');return go('deleted',0,true)}
   if(action==='deleteChat')notify('Chat deleted.')
   if(action==='deleteChat'&&page==='chat')return go('chats',0,true)
   if(action==='removeSource')notify('Source removed from future retrieval.')
   if(action==='grant'){notify('Access granted.');form.reset()}
   render()
 })
})
document.addEventListener('keydown',e=>{
 if(e.key==='Escape')document.body.classList.remove('open')
 if(e.target.id==='message'&&e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();e.target.form.requestSubmit()}
})
modal.addEventListener('cancel',e=>{if(working)e.preventDefault()})
document.addEventListener('input',e=>{
 const f=e.target
 if(f.id==='search'){
   const found=filterProfiles(state.profiles,f.value)
   $('#results').textContent=f.value?'Search results':'All profiles'
   $('#count').textContent=found.length+' profile'+(found.length===1?'':'s')
   $('#profiles').innerHTML=cards(found)||empty('No profiles match your search.')
 }
 if(f.name==='name'&&page==='edit'&&!modal.open){
   clearTimeout(nameTimer)
   const hint=$('#availability'), value=f.value
   f.setCustomValidity('')
   if(!f.validity.valid){hint.textContent='Use 3–40 letters, numbers, periods, hyphens or underscores.';return}
   if(value.toLowerCase()===profile(id)?.name.toLowerCase()){hint.textContent='Current profile name.';return}
   hint.textContent='Checking availability…'
   nameTimer=setTimeout(async()=>{
     try{
       const data=await api('available',{name:value})
       if(f.value===value&&f.isConnected){
         hint.textContent=data.available?'Name available.':'This name is taken.'
         f.setCustomValidity(data.available?'':'Choose a different profile name.')
       }
     }catch(e){hint.textContent=e.message}
   },300)
 }
})
document.addEventListener('change',async e=>{
 const f=e.target
 if(f.id==='provider'){
   $('#cloudNote').hidden=f.value==='local'
   $('#consent').checked=false
 }
 if(f.name==='format')$('#source-input').innerHTML=sourceInput(f.value)
 if(f.name==='visibility')$('#visibility').textContent=visibilityHint(f.value)
 if(f.name==='file'&&f.files[0]&&f.form.dataset.form==='addSource')f.form.elements.namedItem('name').value=f.files[0].name
 if(f.name==='picture'&&f.files[0]){
   const file=f.files[0]
   if(file.size>2097152||!['image/png','image/jpeg','image/webp'].includes(file.type)){
     f.value='';notify('Choose a PNG, JPEG or WebP up to 2 MB.',true);return
   }
   try{
     const picture=await dataURL(file)
     if(f.isConnected&&f.files[0]===file)$('.preview').outerHTML=portrait({picture},'avatar preview')
   }catch(e){notify(e.message,true)}
 }
})
async function start(){
 try{await refresh()}
 catch(e){root.innerHTML='<div class="boot">'+h(e.message)+' '+btn('Retry','retry')+'</div>'}
}
start()



