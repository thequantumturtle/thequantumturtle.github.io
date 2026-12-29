/* Read-only CHSH visual displays. No gameplay state or random sampling lives here. */
(function(){
"use strict";
function node(tag,className,text){
 const result=document.createElement(tag);
 if(className)result.className=className;
 if(text!==undefined&&text!==null)result.textContent=String(text);
 return result;
}
function add(parent,tag,className,text){
 const result=node(tag,className,text);parent.append(result);return result;
}
function clampProbability(value){
 return Math.max(0,Math.min(1,Number(value)));
}
function pct(value){
 return (100*value).toFixed(1).replace(/\.0$/,"")+"%";
}
function settingLabel(question,angle){
 const q=question===0||question===1?"Question "+question+" · ":"";
 return q+(Number.isFinite(angle)?angle+"° setting":"Select a setting");
}
function publicProbability(value){
 return typeof value==="number"&&Number.isFinite(value)?clampProbability(value):null;
}
function addChannelGeometry(parent,p,bit,animateOutcome=true){
 const channels=add(parent,"div","chsh-qvis-channels");
 channels.setAttribute("aria-hidden","true");
 [p,1-p].forEach((prob,n)=>{
  const channel=add(channels,"span","chsh-qvis-channel");
  const lit=bit===n;
  channel.dataset.bit=String(n);
  channel.dataset.lit=String(lit);
  channel.dataset.zero=String(prob===0);
  channel.style.setProperty("--channel-thickness",(12*prob)+"px");
  channel.style.setProperty("--channel-opacity",String(prob===0?0:.4+.6*prob));
  if(lit&&animateOutcome)add(channel,"span","chsh-qvis-pulse");
 });
 return channels;
}
function addChannelLabels(parent,p,labels){
 const group=add(parent,"div","chsh-qvis-channel-labels");
 group.setAttribute("role","group");
 group.setAttribute("aria-label","Expected probabilities");
 [p,1-p].forEach((prob,n)=>{
  const label=add(group,"span",null,labels[n]+": "+pct(prob));
  label.dataset.bit=String(n);
 });
 return group;
}
function renderProbabilityChannels(panel,options){
 if(!panel)return;
 const o=options||{};
 const p=publicProbability(o.probability0);
 if(p===null){panel.replaceChildren();return;}
 const view=node("div","chsh-qvis-probability-view");
 const labels=Array.isArray(o.labels)&&o.labels.length===2?o.labels:["Match","Differ"];
 addChannelGeometry(view,p,null);
 addChannelLabels(view,p,labels);
 panel.replaceChildren(view);
}
function renderConditionalState(panel,options){
 if(!panel)return;
 const o=options||{};
 const basis=o.basisAngle;
 if(!Number.isFinite(basis)){panel.replaceChildren();return;}
 const hasState=Number.isFinite(o.stateAngle)&&(o.aliceBit===0||o.aliceBit===1);
 const p=hasState?publicProbability(o.probability0):null;
 const orthogonal=basis+90;
 const card=node("section","chsh-qvis-conditional");
 card.dataset.conditioned=String(hasState);
 card.setAttribute("aria-label",hasState?"Bob's state conditioned on Alice's measured result":"Bob's measurement basis before conditioning");
 add(card,"h3",null,hasState?"Bob's conditional state":"Bob's measurement basis");
 const body=add(card,"div","chsh-qvis-conditional-body");
 const plot=add(body,"div","chsh-qvis-conditional-plot");
 plot.setAttribute("role","img");
 const axisDescription="Bob's measurement basis: 0-axis "+basis+"°, 1-axis "+orthogonal+"°.";
 plot.setAttribute("aria-label",axisDescription+(hasState?" Conditional state direction "+o.stateAngle+"°, given Alice's result "+o.aliceBit+".":" No single state direction yet."));
 [basis,orthogonal].forEach((angle,bit)=>{
  const axis=add(plot,"span","chsh-qvis-conditional-axis");
  axis.dataset.bit=String(bit);
  axis.style.setProperty("--qvis-angle",(-angle)+"deg");
 });
 if(hasState){
  const vector=add(plot,"span","chsh-qvis-conditional-vector");
  vector.style.setProperty("--qvis-angle",(-o.stateAngle)+"deg");
 }
 add(plot,"span","chsh-qvis-conditional-hub");
 const legend=add(body,"div","chsh-qvis-conditional-legend");
 if(hasState){
  const key=add(legend,"div","chsh-qvis-conditional-key","Conditional state: "+o.stateAngle+"°");
  key.dataset.kind="state";
  add(legend,"p","chsh-qvis-conditional-context","Given Alice's result "+o.aliceBit+".");
 }else{
  add(legend,"p","chsh-qvis-conditional-context","No single state direction yet");
 }
 [[basis,"axis0","Bob's 0-axis"],[orthogonal,"axis1","Bob's 1-axis"]].forEach(([angle,kind,label])=>{
  const key=add(legend,"div","chsh-qvis-conditional-key",label+": "+angle+"°");
  key.dataset.kind=kind;
 });
 if(p!==null){
  const probs=add(card,"div","chsh-qvis-conditional-probabilities");
  add(probs,"p","chsh-qvis-caption","Chances given Alice's result");
  addChannelGeometry(probs,p,null,false);
  const labels=addChannelLabels(probs,p,["Bob 0","Bob 1"]);
  labels.setAttribute("aria-label","Bob's conditional probabilities given Alice's measured result "+o.aliceBit);
 }
 panel.replaceChildren(card);
}
function renderInstrument(panel,options){
 if(!panel)return;
 const o=options||{};
 const party=o.party==="Bob"?"Bob":"Alice";
 const station=node("section","chsh-qvis-station");
 station.dataset.party=party;
 const isPrivate=Boolean(o.private);
 station.dataset.private=String(isPrivate);
 const angle=isPrivate?null:(typeof o.angle==="number"?o.angle:null);
 const bit=isPrivate?null:((o.bit===0||o.bit===1)?o.bit:null);
 const probability0=isPrivate?null:publicProbability(o.probability0);
 station.setAttribute("aria-label",party+"'s measurement instrument");
 if(!o.compact)add(station,"header",null,party+(party==="Alice"?" (you)":""));
 add(station,"p","chsh-qvis-setting",isPrivate?(o.compact?"Setting private":"Question & setting private"):settingLabel(o.compact?null:o.question,angle));
 const device=add(station,"div","chsh-qvis-device");
 device.setAttribute("aria-hidden","true");
 if(typeof o.inputQubit==="boolean"){
  const slot=add(device,"div","chsh-journey-input-slot");
  if(o.inputQubit){
   const token=add(slot,"span","chsh-journey-input");
   add(token,"i");add(token,"span",null,"Qubit");
  }
 }
 add(device,"div","chsh-qvis-port");
 const casing=add(device,"div","chsh-qvis-casing");
 const dial=add(casing,"div","chsh-qvis-dial");
 if(isPrivate||!Number.isFinite(angle)){
  add(dial,"span","chsh-qvis-private","?");
 }else{
  const axis=add(dial,"span","chsh-qvis-axis");
  axis.style.setProperty("--qvis-angle",(-angle)+"deg");
  const orthogonal=add(dial,"span","chsh-qvis-orthogonal");
  orthogonal.style.setProperty("--qvis-angle",(90-angle)+"deg");
  add(dial,"span","chsh-qvis-hub");
 }
 if(probability0===null)add(device,"div","chsh-qvis-output-line");
 else addChannelGeometry(device,probability0,bit,o.animateOutcome!==false);
 const detectors=add(device,"div","chsh-qvis-detectors");
 [0,1].forEach(n=>{
  const detector=add(detectors,"span","chsh-qvis-detector",n);
  detector.dataset.lit=String(bit===n);
 });
 if(probability0!==null)addChannelLabels(station,probability0,["0","1"]);
 if(!o.compact)add(station,"p","chsh-qvis-readout",isPrivate?"Result private":bit===null?"Ready to measure":"Measured answer: "+bit);
 panel.replaceChildren(station);
}
function split(parent,caption,p,a,b){
 add(parent,"span","chsh-qvis-caption",caption);
 const whole=add(parent,"div","chsh-qvis-split");
 whole.setAttribute("aria-hidden","true");
 const fraction=clampProbability(p);
 add(whole,"span").style.width=(100*fraction)+"%";
 add(whole,"span").style.width=(100*(1-fraction))+"%";
 const labels=add(parent,"div","chsh-qvis-split-labels");
 add(labels,"span",null,a);add(labels,"span",null,b);
}
function readCounts(input){
 const result={};
 ["00","01","10","11"].forEach(key=>{
  const n=Number(input&&input[key]);
  result[key]=Number.isFinite(n)&&n>0?Math.floor(n):0;
 });
 return result;
}
function renderCorrelation(panel,options){
 if(!panel)return;
 const o=options||{};
 const p=typeof o.pMatch==="number"&&Number.isFinite(o.pMatch)?clampProbability(o.pMatch):null;
 const c=readCounts(o.counts);
 const total=c["00"]+c["01"]+c["10"]+c["11"];
 const alice0=c["00"]+c["01"],bob0=c["00"]+c["10"],matches=c["00"]+c["11"];
 const card=node("section","chsh-qvis-correlation");
 add(card,"h3",null,"Random alone, correlated together");
 add(card,"p",null,"Each player alone gets 0 or 1 with equal chance. Changing the settings can change how the two answers are related. Each player's answer stays 50/50, no matter which setting their partner uses.");
 const grid=add(card,"div","chsh-qvis-local");
 [["Alice alone",alice0],["Bob alone",bob0]].forEach(item=>{
  const local=add(grid,"div","chsh-qvis-marginal");
  add(local,"h4",null,item[0]);
  split(local,"Expected",.5,"0: 50%","1: 50%");
  if(total)split(local,"Sampled",item[1]/total,"0: "+pct(item[1]/total),"1: "+pct((total-item[1])/total));
 });
 const pair=add(card,"div","chsh-qvis-pair");
 add(pair,"h4",null,"Alice & Bob together");
 if(p!==null)split(pair,"Expected",p,"Match "+pct(p),"Differ "+pct(1-p));
 if(total){
  split(pair,"Sampled",matches/total,"Match "+matches,"Differ "+(total-matches));
  add(pair,"p","chsh-qvis-sample-total",total.toLocaleString()+" measured pairs · 00: "+c["00"]+" · 01: "+c["01"]+" · 10: "+c["10"]+" · 11: "+c["11"]);
 }else{
  add(pair,"p","chsh-qvis-note","Run a sample to compare these predictions with measured results.");
 }
 if(p!==null&&typeof o.needDifferent==="boolean"){
  const required=o.needDifferent?"different":"matching";
  const win=o.needDifferent?1-p:p;
  const trial=add(card,"div","chsh-qvis-trial-result");
  add(trial,"span",null,"This question pair needs "+required+" answers. Predicted chance of winning: ");
  add(trial,"strong",null,pct(win));
 }
 add(card,"p","chsh-qvis-note","Neither player can choose their 0 or 1. They can only see the correlation when they compare their results later.");
 panel.replaceChildren(card);
}
window.ChshQvis={renderInstrument,renderCorrelation,renderProbabilityChannels,renderConditionalState};
})();
