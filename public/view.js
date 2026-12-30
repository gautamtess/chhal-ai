// Every string from a profile, user, or model passes through esc before rendering.
export function esc(value) {
  const entities = { '&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;' }
  return String(value ?? '').replace(/[&<>"']/g, char => entities[char])
}

const paths = {
 discover: 'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0ZM17 7l-3 7-7 3 3-7z',
 profiles:'M15 8a4 4 0 1 1-8 0 4 4 0 0 1 8 0ZM3 21v-1a6 6 0 0 1 6-6h4a6 6 0 0 1 6 6v1M18 5a4 4 0 0 1 0 7m2 3a6 6 0 0 1 3 5',
 account:'M16 8a4 4 0 1 1-8 0 4 4 0 0 1 8 0ZM4 21v-1a6 6 0 0 1 6-6h4a6 6 0 0 1 6 6v1',
 chats:'M21 11a9.5 8.5 0 0 1-13 8L3 21l1.5-5A9.5 8.5 0 1 1 21 11ZM8 11h8',
 requests:'M14 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0ZM2 21a7 7 0 0 1 11-6m2 3 2.5 2.5L23 14',
 knowledge:'M12 6C9 4 5 4 2 5v14c3-1 7-1 10 1 3-2 7-2 10-1V5c-3-1-7-1-10 1v14',
 arrow:'M4 12h16m-6-6 6 6-6 6', back:'M20 12H4m6-6-6 6 6 6', plus:'M12 5v14M5 12h14',
 menu:'M3 6h18M3 12h18M3 18h18', close:'M6 6l12 12M18 6 6 18',send:'M12 20V4m-7 7 7-7 7 7',
 search:'M18 10a8 8 0 1 1-16 0 8 8 0 1 1 16 0Zm-2 6 6 6',
 check:'M4 13l5 5L20 6',lock:'M5 10h14v11H5zM8 10V7a4 4 0 0 1 8 0v3m-4 5v2',
 eye:'M2 12C6 2 18 2 22 12c-4 10-16 10-20 0Zm13 0a3 3 0 1 1-6 0 3 3 0 1 1 6 0',
 deleted:'M3 6h18M9 6V3h6v3M5 6l1 15h12l1-15m-9 4v7m4-7v7',
 edit:'m4 15 12-12 5 5L9 20l-6 1zM14 5l5 5',
 spark:'M10 4C11 11 13 12 19 13 13 14 11 15 10 22 9 15 7 14 1 13 7 12 9 11 10 4ZM19 1v6m-3-3h6',
 more:'M9 6l6 6-6 6', logout:'M10 4H4v16h6M9 12h12m-5-5 5 5-5 5',
 file:'M5 2h9l5 5v15H5zM14 2v6h5M9 12h6M9 16h6',
 restore:'M3 4v6h6M3 10a9 9 0 1 1 2 9M12 7v6l3 2',
 settings:'M3 7h5m5 0h8M3 17h8m5 0h5M13 7a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0Zm3 10a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0Z'
}
export function icon(name) {
 return name ? '<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="'+paths[name]+'"/></svg>' : ''
}
export function attr(action, id='', arg=''){
 return 'data-action="'+esc(action)+'" data-id="'+esc(id)+'" data-arg="'+esc(arg)+'"'
}
export function btn(label, action, id, glyph, cls='', arg=''){
 return '<button type="button" class="'+cls+'" '+attr(action,id,arg)+'>'+icon(glyph)+esc(label)+'</button>'
}
export function tool(label,action,id,glyph,arg=''){
 return '<button type="button" class="tool" '+attr(action,id,arg)+' aria-label="'+esc(label)+'" title="'+esc(label)+'">'+icon(glyph)+'</button>'
}
export const labels={public:'Public',visible:'Private · Visible', hidden:'Private · Hidden'}
export function chatProvider(chat,profile,ready){
 if(chat.messages.length) return chat.messages.at(-1).provider||'local'
 return (profile?.cloudAllowed??profile?.sample)&&ready?'groq':'local'
}
export function portrait(p,cls='avatar'){
 const url = p?.picture || ''
 const initial=esc((Array.from((p?.display || p?.name || '').trim())[0]||'?').toUpperCase())
 if (!/^\/portraits\/[\w.-]+\.(?:jpe?g|png)$/i.test(url) && !/^data:image\/(jpeg|png|webp);base64,/i.test(url))
   return '<span class="monogram '+cls+'" aria-hidden="true">'+initial+'</span>'
 return '<img class="'+cls+'" src="'+esc(url)+'" alt="">'
}
export function filterProfiles(profiles,q) {
 const tokens=q.toLowerCase().replace(/^@/,'').trim().split(/\s+/)
 return profiles.filter(p => !p.deleted && tokens.every(t => [p.name,p.display,p.description].some(s => s?.toLowerCase().includes(t))))
}
export function canSend(profile){
 return !!(profile && !profile.deleted && profile.ready && profile.access)
}
export function chatTitle(chat){
 return chat.title || chat.messages.find(m=>m.role==='user')?.content || 'New chat'
}
// A maximum of 20 full turns per DOM insertion. Older pages load on demand.
export function historyPage(messages,end=messages.length){
 const start=Math.max(0,end-40)
 return {earlier:start,items:messages.slice(start,end)}
}
export function uploadStatus(seconds){
 return 'Indexing source · '+Math.floor(seconds/60)+'m '+(seconds%60)+'s'
}
const MiB=1024*1024
export const chunkSize=4*MiB
export const uploadLimits={txt:25,md:25,docx:50,pdf:100,mp3:500,wav:500,m4a:500,mp4:2048,mov:2048,mkv:2048,webm:2048}
export function fileSize(bytes){
 if(bytes<1024)return bytes+' B'
 if(bytes<MiB)return (bytes/1024).toFixed(1)+' KiB'
 if(bytes>=1024*MiB)return +(bytes/MiB/1024).toFixed(2)+' GiB'
 return +(bytes/MiB).toFixed(1)+' MiB'
}
export function checkFile(file,existing){
 if(!file.size)throw Error('Choose a file that contains data.')
 const ext=file.name.split('.').at(-1).toLowerCase()
 if(!file.name.includes('.')||!Object.hasOwn(uploadLimits,ext))throw Error('Choose a supported document or recording.')
 const limit=uploadLimits[ext]*MiB
 if(file.size>limit)throw Error('The limit for '+ext.toUpperCase()+' files is '+fileSize(limit)+'.')
 if(existing&&(existing.size!==file.size||existing.fileName!==file.name||existing.lastModified!==file.lastModified)){
   throw Error('Select the original, unchanged file to resume this upload.')
 }
}
// Compare one slice at a time. Never splice a new file onto a partially uploaded one.
export async function verifyPrefix(file,job,hashes,onChecked){
 checkFile(file,job)
 if(!Array.isArray(hashes)||!Number.isSafeInteger(job.offset)||job.offset<0||job.offset>file.size||
    (job.offset!==file.size&&job.offset%chunkSize!==0)||hashes.length!==Math.ceil(job.offset/chunkSize)){
   throw Error('Upload progress changed. Reopen Knowledge to check the latest status.')
 }
 for(let i=0;i<hashes.length;i++){
   const part=file.slice(i*chunkSize,(i+1)*chunkSize)
   const digest=new Uint8Array(await crypto.subtle.digest('SHA-256',await part.arrayBuffer()))
   const actual=Array.from(digest,n=>n.toString(16).padStart(2,'0')).join('')
   if(actual!==hashes[i])throw Error('The file contents differ from the previous upload. Select the original file.')
   if(!onChecked(i*chunkSize+part.size))return false
 }
 return true
}
export const uploadPending=job=>['uploading','queued','processing'].includes(job?.status)
export function sourceStatus(job,now=Date.now()){
 if(job.status==='uploading')return fileSize(job.offset)+' of '+fileSize(job.size)+' uploaded'
 if(job.status==='queued')return 'Queued for indexing'
 if(job.status==='processing'){
   if(job.total>0)return 'Transcribing · '+Math.floor(job.done/60)+'m '+Math.floor(job.done%60)+'s of '+Math.floor(job.total/60)+'m '+Math.floor(job.total%60)+'s'
   return uploadStatus(Math.max(0,Math.floor(now/1000)-job.started))
 }
 if(job.status==='indexed')return 'Last upload indexed. Started '+new Date(job.started*1000).toLocaleString('en')+'.'
 if(job.status==='interrupted')return 'Indexing was interrupted. Please submit the source again.'
 return job.error||'Last upload failed. Check the material and try again. Previously indexed sources are unchanged.'
}
export function expiry(timestamp){
 return new Date((timestamp+2592000)*1000).toLocaleString('en',{dateStyle:'medium',timeStyle:'short'})
}
