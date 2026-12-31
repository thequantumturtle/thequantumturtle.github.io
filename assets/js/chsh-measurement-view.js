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
const singleFlows=new WeakMap();
const svgNamespace="http://www.w3.org/2000/svg";
const singlePaths=["M141 66 C175 66 177 39 207 39 H230","M141 66 C175 66 177 96 207 96 H230"];
function svgNode(parent,tag,className,attrs,text){
 const result=document.createElementNS(svgNamespace,tag);
 if(className)result.setAttribute("class",className);
 if(attrs)Object.keys(attrs).forEach(key=>result.setAttribute(key,String(attrs[key])));
 if(text!==undefined)result.textContent=String(text);
 if(parent)parent.append(result);
 return result;
}
function svgText(parent,className,x,y,text,size,weight=650,anchor="middle"){
 return svgNode(parent,"text",className,{x,y,"font-size":size,"font-weight":weight,"text-anchor":anchor,fill:"#294b3b"},text);
}
function addMeasuredCheck(parent,x,y,r){
 const marker=svgNode(parent,"g","chsh-measured-check",{transform:"translate("+x+" "+y+")","aria-hidden":"true"});
 svgNode(marker,"circle",null,{r,fill:"#fffdf5",stroke:"#365d49","stroke-width":1});
 svgNode(marker,"path",null,{d:"M"+(-r*.48)+" 0 L"+(-r*.12)+" "+(r*.36)+" L"+(r*.52)+" "+(-r*.43),fill:"none",stroke:"#365d49","stroke-width":1.3,"stroke-linecap":"round","stroke-linejoin":"round"});
 return marker;
}
function buildSingleFlow(panel,kind){
 const local=kind==="local",conditional=kind==="conditional";
 const svg=svgNode(null,"svg","chsh-single-flow",{viewBox:"0 0 340 132",width:"100%",height:"auto",role:"img",focusable:"false"});
 svg.dataset.kind=kind;
 const branchPaths=singlePaths.map((d,bit)=>{
  const guide=svgNode(svg,"path","chsh-single-flow-guide",{d,fill:"none",stroke:"#aaa99e","stroke-width":1.2,"stroke-dasharray":"3 3"});
  guide.dataset.bit=String(bit);
  const branch=svgNode(svg,"path","chsh-single-flow-branch",{d,fill:"none",stroke:bit?"#648fbd":"#529b7a","stroke-linecap":"round","stroke-width":0});
  branch.dataset.bit=String(bit);
  return branch;
 });
 svgNode(svg,"path","chsh-single-flow-input",{d:"M56 66 H85",fill:"none",stroke:"#81988b","stroke-width":5,"stroke-linecap":"round"});
 const state=svgNode(svg,"g","chsh-single-flow-state",{transform:"translate(34 66)"});
 svgNode(state,"circle","chsh-single-flow-state-circle",{r:22,fill:"#f1f8ee",stroke:"#628775","stroke-width":2});
 let stateVector=null;
 if(local){
  // The reduced state has no pure-state direction. Two linked rings identify
  // the shared pair, not a physical channel between the players.
  svgNode(state,"circle","chsh-single-flow-pair-ring",{cx:-5,cy:0,r:9,fill:"none",stroke:"#80659e","stroke-width":2.5});
  svgNode(state,"circle","chsh-single-flow-pair-ring",{cx:5,cy:0,r:9,fill:"none",stroke:"#80659e","stroke-width":2.5});
 }else{
  svgNode(state,"path","chsh-single-flow-state-grid",{d:"M-18 0 H18 M0 -18 V18",stroke:"#a8c0b0","stroke-width":1,"stroke-dasharray":"2 2",fill:"none"});
  stateVector=svgNode(state,"g","chsh-single-flow-state-vector");
  svgNode(stateVector,"path","chsh-single-flow-state-arrow",{d:"M0 0 H16 M11 -4 L17 0 L11 4",fill:"none",stroke:"#a86027","stroke-width":3,"stroke-linecap":"round","stroke-linejoin":"round"});
  svgNode(state,"circle",null,{r:2,fill:"#a86027"});
 }
 const instrument=svgNode(svg,"g","chsh-single-flow-instrument",{transform:"translate(113 66)"});
 svgNode(instrument,"rect","chsh-single-flow-casing",{x:-28,y:-29,width:56,height:58,rx:11,fill:"#d9e7dd",stroke:"#597b6a","stroke-width":2});
 svgNode(instrument,"circle","chsh-single-flow-dial",{r:21,fill:"#fcfdf9",stroke:"#819b8c","stroke-width":1.5});
 const basis=svgNode(instrument,"g","chsh-single-flow-basis");
 const axis0=svgNode(basis,"path","chsh-single-flow-axis",{d:"M-17 0 H17",stroke:"#376d5c","stroke-width":3.8,"stroke-linecap":"round",fill:"none"});
 axis0.dataset.bit="0";
 const axis1=svgNode(basis,"path","chsh-single-flow-axis",{d:"M0 -17 V17",stroke:"#567ba4","stroke-width":3,"stroke-dasharray":"3 2","stroke-linecap":"round",fill:"none"});
 axis1.dataset.bit="1";
 svgNode(instrument,"circle",null,{r:3,fill:"#3e6054",stroke:"#fff","stroke-width":1});
 const stateHeading=svgText(svg,"chsh-single-flow-title",32,14,local?"Pair":conditional?"Predicted":"Starting",13.5,750);
 if(!local)stateHeading.setAttribute("textLength","58");
 stateHeading.setAttribute("lengthAdjust","spacingAndGlyphs");
 svgText(svg,"chsh-single-flow-title",32,29,local?"qubit":"state",13.5,750);
 const toolHeading=svgText(svg,"chsh-single-flow-title",116,14,"Measuring",13.5,750);
 toolHeading.setAttribute("textLength","81");
 toolHeading.setAttribute("lengthAdjust","spacingAndGlyphs");
 svgText(svg,"chsh-single-flow-title",116,29,"basis",13.5,750);
 svgText(svg,"chsh-single-flow-title",261,14,local?"Local chances":conditional?"Bob’s chances":"Expected chances",15,750);
 const stateAngle=svgText(svg,"chsh-single-flow-angle",34,112,"",17,800);
 const basisAngle=svgText(svg,"chsh-single-flow-angle",113,112,"",17,800);
 const pulseLayer=svgNode(svg,"g","chsh-single-flow-pulses",{"aria-hidden":"true"});
 const detectors=[39,96].map((y,bit)=>{
  const detector=svgNode(svg,"g","chsh-single-flow-detector",{transform:"translate(245 "+y+")"});
  detector.dataset.bit=String(bit);
  svgNode(detector,"rect","chsh-single-flow-detector-box",{x:-15,y:-17,width:30,height:34,rx:7,fill:"#fffcf0",stroke:"#6f9581","stroke-width":2});
  svgText(detector,"chsh-single-flow-detector-bit",0,7,bit,21,900);
  return detector;
 });
 const percents=[39,96].map((y,bit)=>{
  const label=svgText(svg,"chsh-single-flow-percent",336,y+7,"",20,850,"end");
  label.dataset.bit=String(bit);
  return label;
 });
 panel.replaceChildren(svg);
 return {svg,stateVector,basis,stateAngle,basisAngle,branchPaths,detectors,percents,pulseLayer,kind};
}
function buildCompactLocalFlow(panel){
 const svg=svgNode(null,"svg","chsh-single-flow chsh-compact-local-flow",{viewBox:"0 0 176 94",width:"100%",height:"auto",role:"img",focusable:"false"});
 svg.dataset.kind="local";svg.dataset.compact="true";
 const status=svgText(svg,"chsh-local-status",4,13,"",14,800,"start");
 const body=svgNode(svg,"g",null,{transform:"translate(0 14)"});
 const paths=["M67 37 C80 37 79 15 91 15 H97","M67 37 C80 37 79 59 91 59 H97"];
 const branchPaths=paths.map((d,bit)=>{
  svgNode(body,"path","chsh-single-flow-guide",{d,fill:"none",stroke:"#9eaa9f","stroke-width":1.1,"stroke-dasharray":"2.5 2.5"});
  const branch=svgNode(body,"path","chsh-single-flow-branch",{d,fill:"none",stroke:bit?"#648fbd":"#529b7a","stroke-linecap":"round","stroke-width":0});
  branch.dataset.bit=String(bit);return branch;
 });
 svgNode(body,"path","chsh-single-flow-input",{d:"M28 37 H38",fill:"none",stroke:"#81988b","stroke-width":3,"stroke-linecap":"round"});
 const state=svgNode(body,"g","chsh-single-flow-state",{transform:"translate(15 37)"});
 svgNode(state,"circle","chsh-single-flow-state-circle",{r:13,fill:"#f1f8ee",stroke:"#628775","stroke-width":1.6});
 const rings=svgNode(state,"g","chsh-local-pair-source");
 for(const cx of [-3,3])svgNode(rings,"circle","chsh-single-flow-pair-ring",{cx,cy:0,r:5.5,fill:"none",stroke:"#80659e","stroke-width":1.6});
 const conditionalState=svgNode(state,"g","chsh-local-predicted-state");
 svgNode(conditionalState,"path","chsh-single-flow-state-grid",{d:"M-10 0 H10 M0 -10 V10",stroke:"#a8c0b0","stroke-width":.8,"stroke-dasharray":"1.5 1.5",fill:"none"});
 const stateVector=svgNode(conditionalState,"g","chsh-single-flow-state-vector");
 svgNode(stateVector,"path","chsh-single-flow-state-arrow",{d:"M0 0 H9 M6 -3 L10 0 L6 3",fill:"none",stroke:"#a86027","stroke-width":2.2,"stroke-linecap":"round","stroke-linejoin":"round"});
 svgNode(conditionalState,"circle",null,{r:1.5,fill:"#a86027"});
 const instrument=svgNode(body,"g","chsh-single-flow-instrument",{transform:"translate(51 37)"});
 svgNode(instrument,"rect","chsh-single-flow-casing",{x:-16,y:-17,width:32,height:34,rx:6,fill:"#d9e7dd",stroke:"#597b6a","stroke-width":1.7});
 svgNode(instrument,"circle","chsh-single-flow-dial",{r:12,fill:"#fcfdf9",stroke:"#819b8c","stroke-width":1});
 const basis=svgNode(instrument,"g","chsh-single-flow-basis");
 const axis0=svgNode(basis,"path","chsh-single-flow-axis",{d:"M-9 0 H9",stroke:"#376d5c","stroke-width":2.5,"stroke-linecap":"round",fill:"none"});
 axis0.dataset.bit="0";
 const axis1=svgNode(basis,"path","chsh-single-flow-axis",{d:"M0 -9 V9",stroke:"#567ba4","stroke-width":2.2,"stroke-dasharray":"2 1.5","stroke-linecap":"round",fill:"none"});
 axis1.dataset.bit="1";
 svgNode(instrument,"circle",null,{r:1.7,fill:"#3e6054",stroke:"#fff","stroke-width":.6});
 const basisAngle=svgText(body,"chsh-single-flow-angle",51,75,"",16,800);
 const stateAngle=svgText(body,"chsh-local-state-angle",15,75,"",10.5,800);
 const pulseLayer=svgNode(body,"g","chsh-single-flow-pulses",{"aria-hidden":"true"});
 const detectors=[15,59].map((y,bit)=>{
  const detector=svgNode(body,"g","chsh-single-flow-detector",{transform:"translate(104 "+y+")"});
  detector.dataset.bit=String(bit);
  svgNode(detector,"rect","chsh-single-flow-detector-box",{x:-10,y:-11,width:20,height:22,rx:4,fill:"#fffcf0",stroke:"#6f9581","stroke-width":1.5});
  svgText(detector,"chsh-single-flow-detector-bit",0,5,bit,16,900);
  addMeasuredCheck(detector,9,-10,4.6);
  return detector;
 });
 const percents=[15,59].map((y,bit)=>{
  const label=svgText(body,"chsh-single-flow-percent",174,y+5,"",17.5,850,"end");label.dataset.bit=String(bit);return label;
 });
 panel.replaceChildren(svg);
 return {svg,status,stateVector,basis,stateAngle,basisAngle,branchPaths,detectors,percents,pulseLayer,kind:"local",compact:true,paths,inletPath:"M15 37 H51",maxWidth:14,pulseRadius:3.5};
}
function rotateSingleFlow(part,angle){
 part.dataset.angle=String(angle);
 part.style.setProperty("--flow-angle",(-angle)+"deg");
 part.setAttribute("transform","rotate("+(-angle)+")");
}
function renderSingleExperiment(panel,options){
 if(!panel)return;
  const o=options||{};
 const kind=o.kind==="local"?"local":o.kind==="conditional"?"conditional":"single";
 const local=kind==="local",compact=local&&Boolean(o.compact);
  // Competition: use the same local geometry without ever accepting a private
  // angle, probability, or bit. A cleared dial and placeholders are not data.
  if(compact&&o.private===true){
   let view=singleFlows.get(panel);
   if(!view||panel.firstChild!==view.svg||view.svg.dataset.private!=="true"){
    view=buildCompactLocalFlow(panel);singleFlows.set(panel,view);
    view.svg.dataset.private="true";view.svg.dataset.source="pair";view.svg.dataset.status="private";
    view.svg.setAttribute("aria-label","Bob's local qubit from the entangled pair. Measurement basis and answer private until the referee reveal.");
    view.status.textContent="Basis private";
    view.basis.replaceChildren();view.basisAngle.textContent="?";
    view.percents.forEach(label=>label.textContent="?");
   }
   return;
  }
  const p=publicProbability(o.probability0);
 if((!local&&!Number.isFinite(o.preparedAngle))||!Number.isFinite(o.measurementAngle)||p===null){
  panel.replaceChildren();singleFlows.delete(panel);return;
 }
 let view=singleFlows.get(panel);
  if(!view||panel.firstChild!==view.svg||view.kind!==kind||Boolean(view.compact)!==compact||view.svg.dataset.private==="true"){
  view=compact?buildCompactLocalFlow(panel):buildSingleFlow(panel,kind);singleFlows.set(panel,view);
 }
 const bit=(o.bit===0||o.bit===1)?o.bit:null;
 view.svg.dataset.measuring=String(Boolean(o.measuring));
 view.svg.dataset.outcome=bit===null?"none":String(bit);
 const predicted=compact&&o.party==="Bob"&&(o.givenAliceBit===0||o.givenAliceBit===1)&&Number.isFinite(o.predictedAngle);
 const conditioned=compact&&o.party==="Bob"&&bit===null&&(o.givenAliceBit===0||o.givenAliceBit===1);
 if(compact)view.svg.dataset.source=predicted?"conditional":"pair";
 if(compact){
  const status=bit!==null?"measured":conditioned?"conditional":o.measuring?"measuring":"ready";
  view.svg.dataset.status=status;
  view.status.textContent=bit!==null?"✓ Measured: "+bit:conditioned?"Given Alice’s "+o.givenAliceBit:o.measuring?"Measuring…":"Not measured";
 }

 if(view.stateVector&&(!compact||predicted))rotateSingleFlow(view.stateVector,compact?o.predictedAngle:o.preparedAngle);
 rotateSingleFlow(view.basis,o.measurementAngle);
 view.stateAngle.textContent=predicted?o.predictedAngle+"°":local?"":o.preparedAngle+"°";
 if(predicted){
  // The compact source has a 30-unit label slot. Fit long angles without
  // clipping the leading digit or touching the adjacent basis angle.
  view.stateAngle.setAttribute("textLength",String(Math.min(27,6*view.stateAngle.textContent.length)));
  view.stateAngle.setAttribute("lengthAdjust","spacingAndGlyphs");
 }
 view.basisAngle.textContent=o.measurementAngle+"°";
 const chances=[p,1-p];
 chances.forEach((prob,n)=>{
  const branch=view.branchPaths[n];
  const width=(view.maxWidth??28)*prob;
  branch.dataset.zero=String(prob===0);
  branch.dataset.lit=String(bit===n);
  branch.dataset.probability=String(prob);
  branch.style.setProperty("--flow-width",width+"px");
  branch.setAttribute("stroke-width",String(width));
  view.detectors[n].dataset.lit=String(bit===n);
  view.percents[n].textContent=pct(prob);
  if(compact)view.percents[n].setAttribute("textLength",String(view.percents[n].textContent.length>=5?55:view.percents[n].textContent.length===4?43:view.percents[n].textContent.length===3?34:24));
  if(compact)view.percents[n].setAttribute("lengthAdjust","spacingAndGlyphs");

 });
 const context=conditioned?"Bob's predicted chances given Alice's measured "+o.givenAliceBit+". "+(predicted?"Predicted input state "+o.predictedAngle+" degrees. ":"")+"Bob alone still sees 50/50. ":predicted?"Bob's prior predicted input state "+o.predictedAngle+" degrees, given Alice's "+o.givenAliceBit+". ":local?(o.party==="Bob"?"Bob":"Alice")+"'s local qubit from the entangled pair. "+(bit===null?"No single state direction. ":""):kind==="conditional"?"Bob's conditional state "+o.preparedAngle+" degrees, given Alice's result "+o.aliceBit+". ":"Starting state "+o.preparedAngle+" degrees. ";
 const chanceLabel=compact&&bit!==null?"Known result":conditioned||kind==="conditional"?"Conditional chances":local?"Local chances":"Expected chances";
 view.svg.setAttribute("aria-label",context+"Measurement basis "+o.measurementAngle+" degrees, with a solid 0-axis and dashed 1-axis. "+chanceLabel+": 0, "+pct(p)+"; 1, "+pct(1-p)+". "+(kind==="conditional"||conditioned?"Shared prediction, not Bob's measurement result.":bit===null?(o.measuring?"Measuring.":"Ready to measure."):"Measured answer "+bit+"."));
 view.pulseLayer.replaceChildren();
 const reduced=typeof window.matchMedia==="function"&&window.matchMedia("(prefers-reduced-motion: reduce)").matches;
 if(local&&o.measuring&&bit===null&&!reduced){
  // A small marker travels from the pair-qubit icon into the same measuring tool.
  const inlet=svgNode(view.pulseLayer,"circle","chsh-single-flow-inlet-pulse",{r:view.pulseRadius??5.5,fill:"#fff9dd",stroke:"#80659e","stroke-width":1.5,opacity:0});
  const move=svgNode(inlet,"animateMotion",null,{path:view.inletPath??"M34 66 H113",dur:".48s",begin:"indefinite",fill:"freeze"});
  const fade=svgNode(inlet,"animate",null,{attributeName:"opacity",values:"1;1;0",keyTimes:"0;.84;1",dur:".48s",begin:"indefinite",fill:"freeze"});
  if(typeof move.beginElement==="function")move.beginElement();
  if(typeof fade.beginElement==="function")fade.beginElement();
 }
 if(bit!==null&&o.animateOutcome!==false&&!reduced){
  const pulse=svgNode(view.pulseLayer,"circle","chsh-single-flow-pulse",{r:view.pulseRadius??5.5,fill:"#fff9dd",stroke:"#365d49","stroke-width":1.5,opacity:0});
  pulse.dataset.bit=String(bit);
  const move=svgNode(pulse,"animateMotion",null,{path:(view.paths??singlePaths)[bit],dur:".8s",begin:"indefinite",fill:"freeze"});
  const fade=svgNode(pulse,"animate",null,{attributeName:"opacity",values:"1;1;0",keyTimes:"0;.8;1",dur:".8s",begin:"indefinite",fill:"freeze"});
  if(typeof move.beginElement==="function")move.beginElement();
  if(typeof fade.beginElement==="function")fade.beginElement();
 }
}
function renderConditionalState(panel,options){
 if(!panel)return;
 const o=options||{};
 if(!Number.isFinite(o.basisAngle)){panel.replaceChildren();return;}
 const hasState=Number.isFinite(o.stateAngle)&&(o.aliceBit===0||o.aliceBit===1);
 const p=hasState?publicProbability(o.probability0):null;
 const card=node("section","chsh-qvis-conditional");
 card.dataset.conditioned=String(hasState);
 add(card,"h3",null,hasState?"Bob’s chances given Alice’s "+o.aliceBit:"No single state direction yet");
 if(p!==null){
  const flow=add(card,"div","chsh-conditional-flow");
  renderSingleExperiment(flow,{kind:"conditional",preparedAngle:o.stateAngle,measurementAngle:o.basisAngle,probability0:p,aliceBit:o.aliceBit,animateOutcome:false});
 }
 panel.replaceChildren(card);
}
// Show the publicly known joint distribution, without sampling or revealing a private bit.
const jointSystems=new WeakMap(),jointKeys=["00","01","10","11"];
function buildJointSystem(panel,winMode=false){
 const svg=svgNode(null,"svg","chsh-system-flow",{viewBox:"0 0 340 159",width:"100%",height:"auto",role:"img",focusable:"false"});
 /* The open planner reserves one column for winning-path labels. The
    practice display retains its original geometry and measured-state styling. */
 const aliceX=winMode?145:210,bobX=winMode?182:251,chanceX=winMode?282:334;
 const rows=jointKeys.map((key,i)=>{
  const y=33+36*i,d=winMode?"M56 87 C83 87 96 "+y+" 108 "+y+" H123":"M56 87 C96 87 120 "+y+" 161 "+y+" H188";
  svgNode(svg,"path","chsh-system-guide",{d,fill:"none",stroke:"#b3a8c1","stroke-width":1.2,"stroke-dasharray":"3 3"});
  return {key,y,d};
 });
 rows.forEach(row=>{
  row.path=svgNode(svg,"path","chsh-system-branch",{d:row.d,fill:"none",stroke:"#80659e","stroke-width":0});
  row.path.dataset.pair=row.key;
 });
 const source=svgNode(svg,"g",null);
 svgNode(source,"circle",null,{cx:33,cy:87,r:24,fill:"#f7f3fc",stroke:"#aa97bf","stroke-width":2});
 for(const cx of [27,39])svgNode(source,"circle",null,{cx,cy:87,r:10,fill:"none",stroke:"#80659e","stroke-width":3});
 svgText(svg,"chsh-system-heading",33,120,"Source",13,750);
 for(const [x,label] of [[aliceX,"Alice"],[bobX,"Bob"]])svgText(svg,"chsh-system-heading",x,13,label,13.5,750);
 const chanceHeading=svgText(svg,"chsh-system-heading chsh-system-chance-heading",chanceX,13,"Chance",13.5,750,"end");
 if(winMode)svgText(svg,"chsh-system-heading",316,13,"Win?",13.5,750);
 rows.forEach(row=>{
  const group=svgNode(svg,"g","chsh-system-row");
  group.dataset.pair=row.key;row.group=group;
  svgNode(group,"rect","chsh-system-row-highlight",{x:193,y:row.y-16,width:145,height:32,rx:6,fill:"#e8def2",stroke:"#57446f","stroke-width":1.4,"aria-hidden":"true"});

  row.bits=[0,1].map((j)=>{
   const bit=Number(row.key[j]),x=j?bobX:aliceX;
   const badge=svgNode(group,"g","chsh-system-bit");
   badge.dataset.bit=String(bit);
   svgNode(badge,"rect","chsh-system-bit-box",{x:x-14,y:row.y-14,width:28,height:28,rx:6,fill:bit?"#f4e6ee":"#e4f3f0",stroke:bit?"#87436d":"#176f71","stroke-width":1.8});
   svgText(badge,"chsh-system-bit-label",x,row.y+6,bit,19,850);
   addMeasuredCheck(badge,x+12,row.y-12,5.2);
   return badge;
  });
  row.percent=svgText(group,"chsh-system-percent",chanceX,row.y+6,"",19,850,"end");
  if(winMode)row.winTag=svgText(group,"chsh-system-win-tag",316,row.y+6,"",17,850);
 });
 panel.replaceChildren(svg);
 const pulseLayer=svgNode(svg,"g","chsh-system-pulses",{"aria-hidden":"true"});
 return {svg,rows,pulseLayer,chanceHeading,winMode};
}
function renderJointSystem(panel,options){
 if(!panel)return;
 const o=options||{},alice=o.aliceBit===0||o.aliceBit===1?o.aliceBit:null;
 const bob=alice!==null&&(o.bobBit===0||o.bobBit===1)?o.bobBit:null;
 const stage=bob!==null?"complete":alice!==null?"alice":"ready";
 const raw=jointKeys.map(key=>publicProbability(o.probabilities?.["p"+key]));
 if(raw.some(p=>p===null)||raw.reduce((a,b)=>a+b,0)<=0){panel.replaceChildren();jointSystems.delete(panel);return;}
 const compatible=jointKeys.map(key=>(alice===null||Number(key[0])===alice)&&(bob===null||Number(key[1])===bob));
 const weights=raw.map((p,i)=>compatible[i]?p:0);
 const total=weights.reduce((a,b)=>a+b,0);
 if(total<=0){panel.replaceChildren();jointSystems.delete(panel);return;}
 const chances=weights.map(p=>p/total);
 /* Winning-path labels are predictions for open planning only. A known
    measurement always renders with the original joint-system view. */
 const winMode=stage==="ready"&&(o.winParity===0||o.winParity===1);
 const winning=key=>(Number(key[0])^Number(key[1]))===o.winParity;
 let view=jointSystems.get(panel);
 if(!view||panel.firstChild!==view.svg||view.winMode!==winMode){view=buildJointSystem(panel,winMode);jointSystems.set(panel,view);}
 view.svg.dataset.stage=stage;
 view.chanceHeading.textContent=stage==="complete"?"Known":"Chance";
 if(winMode)view.svg.dataset.winParity=o.winParity===0?"match":"differ";
 view.rows.forEach((row,i)=>{
  const probability=chances[i],selected=stage==="complete"&&compatible[i];
  row.path.dataset.probability=String(probability);
  row.path.dataset.zero=String(probability===0);
  row.path.dataset.selected=String(selected);
  row.path.setAttribute("stroke-width",String(28*probability));
  row.path.setAttribute("stroke",selected?"#57446f":"#80659e");
  row.group.dataset.selected=String(selected);
  row.group.dataset.compatible=String(compatible[i]);
  row.bits.forEach((badge,j)=>{badge.dataset.lit=String(compatible[i]&&(j===0?alice!==null:bob!==null));});
  row.percent.textContent=winMode?(100*probability).toFixed(2)+"%":pct(probability);
  if(winMode){
   // Reserve space for the full two-decimal label across browser fonts.
   row.percent.setAttribute("textLength",String(row.percent.textContent.length>=6?75:62));
   row.percent.setAttribute("lengthAdjust","spacingAndGlyphs");
   const wins=winning(row.key);
   row.group.dataset.win=String(wins);
   row.path.dataset.win=String(wins);
   row.winTag.textContent=wins?"WIN":"—";
   row.winTag.setAttribute("fill",wins?"#365d49":"#796e87");
  }
 });
 view.pulseLayer.replaceChildren();
 const reduced=typeof window.matchMedia==="function"&&window.matchMedia("(prefers-reduced-motion: reduce)").matches;
 if(o.animateOutcome&&stage==="complete"&&!reduced){
  const row=view.rows.find(r=>r.key===String(alice)+String(bob));
  const pulse=svgNode(view.pulseLayer,"circle","chsh-system-pulse",{r:5.5,fill:"#fff9dd",stroke:"#57446f","stroke-width":1.5,opacity:0});
  pulse.dataset.pair=row.key;
  const motion=svgNode(pulse,"animateMotion",null,{path:row.d,dur:".72s",begin:"indefinite",fill:"freeze"});
  const fade=svgNode(pulse,"animate",null,{attributeName:"opacity",values:"1;1;0",keyTimes:"0;.82;1",dur:".72s",begin:"indefinite",fill:"freeze"});
  if(typeof motion.beginElement==="function")motion.beginElement();
  if(typeof fade.beginElement==="function")fade.beginElement();
 }
 view.svg.setAttribute("aria-label",(stage==="ready"?"Joint outcome probabilities":stage==="alice"?"Joint probabilities given Alice's "+alice:"Measured pair "+alice+bob)+": "+jointKeys.map((key,i)=>key+", "+(winMode?(100*chances[i]).toFixed(2)+"%"+(winning(key)?", winning path":", not a winning path"):pct(chances[i]))).join("; ")+".");
}
function renderPairFlow(panel,probability0){
 if(!panel)return;
 const p=publicProbability(probability0);
 if(p===null){panel.replaceChildren();return;}
 const svg=svgNode(null,"svg","chsh-joint-flow",{viewBox:"0 0 340 82",width:"100%",height:"auto",role:"img",focusable:"false","aria-label":"Expected pair results: Match "+pct(p)+", Differ "+pct(1-p)});
 [p,1-p].forEach((prob,bit)=>{
  const y=bit?62:20, d="M10 41 C48 41 54 "+y+" 94 "+y+" H134";
  const guide=svgNode(svg,"path",null,{d,fill:"none",stroke:"#b5ab98","stroke-width":1.2,"stroke-dasharray":"3 3"});
  const branch=svgNode(svg,"path","chsh-joint-flow-branch",{d,fill:"none",stroke:bit?"#a17b48":"#6a7954","stroke-width":26*prob,"stroke-linecap":"round"});
  branch.dataset.probability=String(prob);branch.dataset.zero=String(prob===0);
  svgNode(svg,"text","chsh-joint-flow-label",{x:150,y:y+6,"font-size":17,"font-weight":750,fill:bit?"#745426":"#4d603d"},bit?"Differ":"Match");
  svgNode(svg,"text","chsh-joint-flow-percent",{x:333,y:y+7,"font-size":20,"font-weight":850,"text-anchor":"end",fill:bit?"#745426":"#4d603d"},pct(prob));
 });
 panel.replaceChildren(svg);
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
  detector.dataset.bit=String(n);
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
window.ChshQvis={renderInstrument,renderCorrelation,renderProbabilityChannels,renderConditionalState,renderSingleExperiment,renderPairFlow,renderJointSystem};
})();
