/* Reusable learning feedback and aggregate engagement. No application state,
   identifiers, browser storage or free text are passed to analytics. */
(function(global){
"use strict";
const categories = new Set(["confusing","bug","suggestion","helpful","other"]);
const slug = /^[a-z][a-z0-9_]{0,47}$/;
const versionPattern = /^\d{1,3}\.\d{1,3}\.\d{1,3}$/;

function contract({application,version,screens}){
 if(!slug.test(application)||!versionPattern.test(version))throw new Error("Invalid learning application");
 function context(stage,screen){
  if(!Object.hasOwn(screens,stage)||!screens[stage].includes(screen))return null;
  return {application,version,stage,screen};
 }
 return context;
}

function configured(endpoint,key){
 try{
  const url=new URL(endpoint);
  return url.protocol==="https:"&&/^[a-z0-9]+\.supabase\.co$/.test(url.hostname)&&
   !url.username&&!url.password&&!url.port&&!url.search&&!url.hash&&
   url.pathname==="/rest/v1/rpc/qt_submit_learning_feedback"&&
   /^sb_publishable_[a-zA-Z0-9_-]+$/.test(key);
 }catch{return false;}
}

async function sendFeedback(endpoint,key,context,category,comment,fetcher=global.fetch.bind(global)){
 if(!configured(endpoint,key)||!context||!categories.has(category)||typeof comment!=="string"||comment.length>1000)
  throw new Error("Feedback unavailable or invalid");
 const headers={"Content-Type":"application/json",apikey:key,Accept:"application/json"};
 const controller=new AbortController();
 const timeout=global.setTimeout(()=>controller.abort(),12000);
 try{
  const response=await fetcher(endpoint,{
   method:"POST",headers,credentials:"omit",referrerPolicy:"no-referrer",cache:"no-store",signal:controller.signal,
   body:JSON.stringify({p_application:context.application,p_version:context.version,p_stage:context.stage,
    p_screen:context.screen,p_category:category,p_comment:comment.trim()})
  });
  if(!response.ok||await response.json()!==true)throw new Error("Feedback not confirmed");
 }finally{global.clearTimeout(timeout);}
}

function mountFeedback(container,{getContext,describe}){
 if(!container)return;
 const open=container.querySelector(".qt-feedback-open"),dialog=container.querySelector("dialog");
 if(typeof dialog.showModal!=="function")return;
 const form=dialog.querySelector("form"),category=form.querySelector("select"),comment=form.querySelector("textarea");
 const status=form.querySelector(".qt-feedback-status"),label=form.querySelector(".qt-feedback-context");
 const close=form.querySelector(".qt-feedback-close"),send=form.querySelector(".qt-feedback-send");
 const endpoint=container.dataset.endpoint||"",key=container.dataset.publicKey||"";
 const enabled=configured(endpoint,key);
 if(!enabled)return; // Never advertise a feedback service that is not configured.
 let context=null,pending=false,done=false;
 function update(){
  category.disabled=comment.disabled=send.disabled=!enabled||pending||done;
  close.disabled=pending;
 }
 open.hidden=false;
 open.addEventListener("click",()=>{
  context=getContext();
  if(!context)return;
  form.reset();pending=false;done=false;
  label.textContent=describe(context);
  status.textContent=enabled?"":"Feedback is not available yet.";
  update();dialog.showModal();
 });
 close.addEventListener("click",()=>{if(!pending)dialog.close();});
 dialog.addEventListener("cancel",event=>{if(pending)event.preventDefault();});
 dialog.addEventListener("close",()=>{form.reset();context=null;open.focus({preventScroll:true});});
 form.addEventListener("submit",async event=>{
  event.preventDefault();
  if(!enabled||pending||done||!context||!form.reportValidity())return;
  const selected=category.value,message=comment.value;
  pending=true;status.textContent="Sending…";update();
  try{
   await sendFeedback(endpoint,key,context,selected,message);
   done=true;form.reset();status.textContent="Thank you for helping us improve this lesson.";
  }catch{
   status.textContent="We couldn’t confirm delivery. Your message is still here. Retrying may send it twice.";
  }finally{pending=false;update();if(done)close.focus({preventScroll:true});}
 });
}

function createEngagement({context,requiredStages,emit}){
 const seen=new Set(),completed=new Set();
 function once(event,ctx,key){
  if(!ctx||seen.has(key))return;
  const nav=global.navigator||{};
  if(nav.globalPrivacyControl===true||nav.doNotTrack==="1"||nav.doNotTrack==="yes"||global.doNotTrack==="1")return;
  const tracker=emit||(typeof global.gtag==="function"?global.gtag:null);
  if(!tracker)return;
  try{tracker("event",event,{application:ctx.application,app_version:ctx.version,stage:ctx.stage,screen:ctx.screen});seen.add(key);}
  catch{/* Learning must work even when analytics is blocked. */}
 }
 return {
  view(stage,screen){
   const ctx=context(stage,screen);
   if(!ctx)return;
   once("qt_learning_start",ctx,"start");
   once("qt_stage_enter",ctx,"stage:"+stage);
   once("qt_screen_view",ctx,"screen:"+stage+":"+screen);
  },
  complete(stage,screen){
   const ctx=context(stage,screen);
   if(!ctx||!requiredStages.includes(stage))return;
   completed.add(stage);
   once("qt_stage_complete",ctx,"complete:"+stage);
   if(requiredStages.every(s=>completed.has(s)))once("qt_learning_complete",ctx,"complete");
  },
  help(stage,screen){once("qt_learning_help",context(stage,screen),"help:"+stage+":"+screen);}
 };
}
const api={contract,configured,sendFeedback,mountFeedback,createEngagement};
if(typeof module==="object"&&module.exports)module.exports=api;
else global.QTLearningFeedback=api;
})(typeof window!=="undefined"?window:globalThis);
