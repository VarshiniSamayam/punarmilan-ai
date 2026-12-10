import React,{useState} from 'react'
import {ArrowRight,Sparkles,Upload} from 'lucide-react'
import {api,apiPath,Milo,Title} from './main'

type Memory={place:string;time:string;activity:string;confirmed:boolean}
const stop=():Memory=>({place:'',time:'',activity:'',confirmed:false})
const categories=['Bottle','Bag','Electronics','Umbrella','Notebook','ID holder','Calculator','Keys','Wallet','Document','Other']
export function ReportForm({kind,demo,ai,busy,run,save}:{kind:'lost'|'found';demo:boolean;ai:boolean;busy:boolean;run:(fn:()=>Promise<void>)=>Promise<void>;save:(data:unknown)=>Promise<void>}){
 const [data,setData]=useState({kind,category:'Bottle',name:'',description:'',location:'',when:'',distinctive:'',private_clue:'',handover:'',dna:{} as Record<string,string>,ghost:false,semantic:'',image:null as string|null,memory:[] as Memory[]})
 const [step,setStep]=useState(0),[note,setNote]=useState(''),[uncertain,setUncertain]=useState<string[]>([]),[message,setMessage]=useState(''),[chat,setChat]=useState<{text:string;source:string}[]>([]),[memory,setMemory]=useState(stop),[latitude,setLatitude]=useState(""),[longitude,setLongitude]=useState("")
 const [photo,setPhoto]=useState<File|null>(null)
 const [photoFields,setPhotoFields]=useState<Record<string,string>|null>(null)
 const [semanticStatus,setSemanticStatus]=useState('')
 const field=(key:'name'|'location'|'when'|'distinctive'|'private_clue'|'handover',label:string,placeholder='',required=false)=><label>{label}<input type={key==='when'?'datetime-local':key==='private_clue'?'password':'text'} maxLength={key==='name'?100:150} required={required} value={data[key]} placeholder={placeholder} onChange={e=>setData({...data,[key]:e.target.value})}/></label>
 const protectedItem=data.ghost||['Electronics','Wallet','ID holder','Document'].includes(data.category)
 function setPrivacy(category:string,ghost:boolean){
   setData(old=>({...old,category,ghost,semantic:''}))
   setSemanticStatus('')
 }
 function removePhoto(){
   setData(old=>({...old,image:null,dna:Object.fromEntries(Object.entries(old.dna).filter(([key,value])=>photoFields?.[key]!==value))}))
   setPhoto(null);setPhotoFields(null);setNote('');setUncertain([])
 }
 function uploadPhoto(analyze:boolean){
   if(!photo||busy)return
   const body=new FormData()
   body.append('file',photo)
   run(async()=>{
     if(photo.size>4_194_304)throw Error('Choose an image under 4 MiB.')
     const params=new URLSearchParams({analyze:String(analyze),category:data.category,ghost:String(data.ghost)})
     const result=await api<{id:string;source:string;observations:{attribute:string;value:string;uncertain:boolean}[]|null}>('/image?'+params,body)
     const additions=Object.fromEntries((result.observations||[]).filter(x=>!x.uncertain&&!data.dna[x.attribute]).map(x=>[x.attribute,x.value]))
     setData(old=>({...old,image:result.id,dna:{...additions,...old.dna}}))
     setPhoto(null)
     setPhotoFields(analyze?additions:null)
     setUncertain((result.observations||[]).filter(x=>x.uncertain).map(x=>x.attribute+' · '+x.value))
     setNote(result.source==='Gemini'?'Gemini observations added for review.':'Photo saved. You can enter visual attributes manually.')
   })
 }
 return <><Title label="NEW CASE" title={'Report a '+kind+' item'} text="Tell Milo what you know. A photo and exact timestamp are optional."/><div className="form-layout"><form className="card" onSubmit={e=>{e.preventDefault();if(step===0&&photo){setNote('Choose how to upload this photo, or remove it to continue.');return}if(step<2)setStep(step+1);else run(()=>save({...data,coordinates:latitude&&longitude?{latitude:Number(latitude),longitude:Number(longitude)}:null}))}}><div className="form-steps">{['Item details','Location & clues','Review'].map((label,i)=><span key={label} aria-current={i===step?'step':undefined}>{i+1}. {label}</span>)}</div>
 {step===0&&<><h2>Item details</h2>{demo&&kind==='lost'&&<button type="button" disabled={busy} onClick={()=>setData({...data,semantic:'',name:'Blue water bottle',description:'Matte blue bottle with silver cap',location:'Library',distinctive:'silver cap',dna:{color:'blue',material:'steel'},when:'2026-12-10T10:00'})}>Use demo bottle details</button>}<div className="grid"><label>Category<select value={data.category} disabled={busy||photoFields!==null} onChange={e=>setPrivacy(e.target.value,data.ghost)}>{categories.map(c=><option key={c}>{c}</option>)}</select></label>{field('name','Item name','e.g. Blue water bottle',true)}</div><label>Description<textarea required minLength={3} maxLength={800} value={data.description} disabled={busy} onChange={e=>{setData({...data,description:e.target.value,semantic:''});setSemanticStatus('')}} placeholder="What does the item look like?"/></label>
 <label className="check"><input type="checkbox" checked={protectedItem} disabled={busy||photoFields!==null||(protectedItem&&!data.ghost)} onChange={e=>setPrivacy(data.category,e.target.checked)}/> Ghost Mode · hide details and photos from the other party</label>
 {ai&&!protectedItem&&<div className="actions"><button type="button" disabled={busy||data.description.trim().length<3} onClick={()=>run(async()=>{
   const result=await api<{keywords:string}>('/description-analysis',{description:data.description,category:data.category,ghost:data.ghost})
   setData(old=>({...old,semantic:result.keywords}))
   setSemanticStatus(result.keywords?'Gemini matching keywords added.':'Gemini keywords unavailable. You can still file your report.')
 })}>Analyze description with Gemini</button><small role="status">{semanticStatus}</small></div>}
 {!data.image&&<label className="upload"><Upload size={20}/> Optional item photo<input type="file" accept="image/jpeg,image/png,image/webp" disabled={busy} onChange={e=>{setPhoto(e.target.files?.[0]||null);e.target.value='';setNote('')}}/></label>}
 {photo&&<><p><strong>{photo.name}</strong></p><p>{protectedItem?'Ghost Mode is on. This photo stays in private storage.':'Choose whether to send this photo to Gemini for analysis.'}</p><div className="actions"><button type="button" disabled={busy} onClick={()=>uploadPhoto(false)}>Upload without AI</button>{ai&&!protectedItem&&<button type="button" disabled={busy} onClick={()=>uploadPhoto(true)}>Send photo to Gemini</button>}<button type="button" disabled={busy} onClick={removePhoto}>Remove selected photo</button></div></>}
 {data.image&&<><img className="preview" src={apiPath('/image/'+data.image)} alt="Uploaded item"/>{photoFields!==null&&<p>This photo was sent to Gemini. Remove it to change its category or privacy settings.</p>}<button type="button" disabled={busy} onClick={removePhoto}>Remove photo</button></>}
 <p role="status">{note||(!ai?'Gemini image analysis unavailable. Manual details are enabled.':'Review extracted observations before filing.')}</p>{uncertain.map(x=><p key={x}>Uncertain observation · {x}</p>)}<div className="grid">{[...new Set(['color','brand','material','shape',...Object.keys(data.dna)])].map(k=><label key={k} className="capitalize">{k}<input maxLength={120} value={data.dna[k]||''} onChange={e=>setData({...data,dna:{...data.dna,[k]:e.target.value}})}/></label>)}</div></>}
 {step===1&&<><h2>Where and when?</h2>{field('location',kind==='lost'?'Last known location':'Found location','e.g. Library')}{field('when','Approximate date and time')}<details><summary>Optional location coordinates</summary><p>Use approximate coordinates for a public place.</p><div className="grid"><label>Latitude<input type="number" min={-90} max={90} step="any" value={latitude} required={!!longitude} onChange={e=>setLatitude(e.target.value)}/></label><label>Longitude<input type="number" min={-180} max={180} step="any" value={longitude} required={!!latitude} onChange={e=>setLongitude(e.target.value)}/></label></div></details>{field('distinctive','Shareable distinctive feature','e.g. Silver cap')}{field('private_clue','Private ownership clue','Keep passwords and unlock codes out')}{kind==='found'&&field('handover','Preferred public handover location','e.g. Library reception')}{kind==='lost'&&<details><summary>Reconstruct your route</summary><p>List where you last held the item and places you visited afterward.</p><div className="grid"><label>Place<input maxLength={120} value={memory.place} onChange={e=>setMemory({...memory,place:e.target.value})}/></label><label>Approximate time<input type="time" value={memory.time} onChange={e=>setMemory({...memory,time:e.target.value})}/></label></div><label>Activity<input value={memory.activity} maxLength={120} onChange={e=>setMemory({...memory,activity:e.target.value})}/></label><label className="check"><input type="checkbox" checked={memory.confirmed} onChange={e=>setMemory({...memory,confirmed:e.target.checked})}/> Confirmed recollection</label><button type="button" disabled={!memory.place.trim()||data.memory.length>=10} onClick={()=>{setData({...data,memory:[...data.memory,memory]});setMemory(stop())}}>Add timeline stop</button>{data.memory.map((m,i)=><p key={i}>{m.time} {m.place} · {m.confirmed?'Confirmed':'Uncertain'} <button className="plain" type="button" onClick={()=>setData({...data,memory:data.memory.filter((_,index)=>index!==i)})}>Remove</button></p>)}</details>}</>}
 {step===2&&<><h2>Review your report</h2><p><b>{data.name}</b> · {data.category}</p><p>{data.description}</p><p>{data.location||'Location unknown'} · {data.when?.replace('T',' ')||'Time unknown'}</p><div className="actions">{Object.entries(data.dna).filter(([,v])=>v).map(([k,v])=><span className="pill" key={k}>{k} · {v}</span>)}</div><p>{data.private_clue?'Private clue added. ':'No private clue supplied. '}{data.memory.length} memory stops.</p></>}
 <div className="actions form-actions">{step>0&&<button type="button" onClick={()=>setStep(step-1)}>Back</button>}<button className="primary" disabled={busy}>{step===2?'File report':'Continue'} <ArrowRight size={17}/></button></div></form>
 <aside className="card milo-panel"><Milo/><h3>Ask Milo</h3><p>{ai?'Describe what you remember. Review any suggested report details.':'Guided prompts are available without Gemini.'}</p><div aria-live="polite">{chat.map((row,i)=><p key={i} className="bubble">{row.text}<small>{row.source}</small></p>)}</div><label>Message Milo<textarea value={message} maxLength={2500} onChange={e=>setMessage(e.target.value)} placeholder="I lost my blue bottle…"/></label><button className="primary" disabled={busy||!message.trim()} onClick={()=>run(async()=>{const result=await api<{reply:string;fields:Record<string,string>;source:string}>('/milo',{message,fields:{name:data.name,location:data.location,description:data.description},history:chat.slice(-6)});setChat([...chat,{text:message,source:'You'},{text:result.reply,source:result.source}]);setMessage('');setData(old=>({...old,name:old.name||result.fields.name?.slice(0,100)||'',location:old.location||result.fields.location?.slice(0,150)||'',description:old.description||result.fields.description||'',dna:{...old.dna,...Object.fromEntries(['color','brand'].filter(k=>result.fields[k]&&!old.dna[k]).map(k=>[k,result.fields[k]]))}}))})}><Sparkles size={16}/> Ask Milo</button></aside></div></>
}
