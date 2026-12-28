/* Presentation-only scene state. Never receives unrevealed question/result values from the model. */
(function (scope) {
  "use strict";
  const phaseLabels = Object.freeze({
    alone:"You are Alice.",
    meet:"Alice and Bob meet.",
    referee:"The referee has one sealed question for each player.",
    plan:"Alice and Bob sit together to agree on a shared plan.",
    separate:"Alice and Bob move apart. They cannot talk.",
    "quantum-receive":"Together, Alice and Bob each receive one qubit from a fresh entangled pair.",
    "quantum-separate":"Alice and Bob separate, taking one unmeasured qubit each. They cannot talk.",
    "quantum-dealing":"The referee delivers independent sealed questions to Alice and Bob. They each still have their unmeasured qubit.",
    dealing:"The referee delivers one sealed question to Alice and a separate sealed question to Bob.",
    answer:"Alice and Bob have received private questions.",
    judging:"Both players submit their answers to the referee.",
    reveal:"The referee reveals the questions and compares the answers.",
    result:"The referee has compared the questions and answers."
  });
  const known = (value) => value===0 || value===1 || value==="0" || value==="1";
  function publicBits(phase, values={}) {
    const allowed = ({
      answer:["x"],
      judging:["x","a"],
      reveal:["x","y","a","b"],
      result:["x","y","a","b"]
    })[phase] || [];
    const bits={};
    ["x","y","a","b"].forEach(key=>{bits[key]=allowed.includes(key)&&known(values[key])?String(values[key]):null;});
    return bits;
  }
  function summary(phase,bits) {
    let label=phaseLabels[phase]||"";
    if(!["answer","judging","reveal","result"].includes(phase))return label;
    label+=" Alice's question is "+(bits.x===null?"private":bits.x)+".";
    label+=" Bob's question is "+(bits.y===null?"private":bits.y)+".";
    if(bits.a!==null)label+=" Alice answers "+bits.a+".";
    if(bits.b!==null)label+=" Bob answers "+bits.b+".";
    else if(phase==="judging"||phase==="reveal")label+=" Bob's answer is private until revealed.";
    return label;
  }
  function render(phase, values={}) {
    const stage=scope.document&&scope.document.getElementById("chsh-story");
    if(!stage)return;
    const live=scope.document.getElementById("chsh-story-live");
    const caption=scope.document.getElementById("chsh-story-caption");
    if(!Object.prototype.hasOwnProperty.call(phaseLabels,phase)){
      stage.hidden=true;stage.dataset.phase="hidden";
      stage.setAttribute("aria-label","");
      live.textContent="";caption.textContent="";
      ["x","y","a","b","fly-a"].forEach(key=>{scope.document.getElementById("chsh-story-"+key).textContent="?";});
      return;
    }
    stage.hidden=false;
    const bits=publicBits(phase,values);
    ["x","y","a","b"].forEach(key=>{
      const node=scope.document.getElementById("chsh-story-"+key),bit=bits[key];
      node.textContent=bit===null?"Private":bit;
      node.parentElement.dataset.private=String(bit===null);
    });
    scope.document.getElementById("chsh-story-fly-a").textContent=bits.a===null?"?":bits.a;
    const spoken=summary(phase,bits);
    stage.setAttribute("aria-label",spoken);
    if(live.textContent!==spoken)live.textContent=spoken;
    const quantum=phase.startsWith("quantum-");
    caption.textContent=phase==="quantum-receive"?"Entangled pair · one qubit each":phase==="quantum-dealing"?"Delivering questions":phase==="dealing"?"Delivering questions":phase==="judging"?"Answers sent":"";
    stage.dataset.fast=String(Boolean(values.fast));
    if(quantum)stage.style.setProperty("--story-flight-duration",values.fast?".3s":".75s");
    else if(values.fast)stage.style.setProperty("--story-flight-duration",phase==="dealing"?".3s":".17s");
    else stage.style.setProperty("--story-flight-duration",phase==="dealing"?"1.25s":".52s");
    stage.dataset.phase=phase;
  }
  /* Read only values already displayed by the game, with an additional phase-based privacy filter. */
  function sync(root){
    if(!root)return;
    const {introStep,planStep,matchView,scene,fastRound}=root.dataset;
    if(Number(introStep)<3){
      render(["alone","meet","referee"][Number(introStep)]||"alone");
      return;
    }
    if(matchView==="quantum-journey"){
      const phase=root.dataset.journeyPhase;
      render(phase==="lesson-receive"?"quantum-receive":["receive","separate","dealing"].includes(phase)?"quantum-"+phase:"hidden",{fast:root.dataset.journeyFast==="true"});
      return;
    }
    if(matchView==="complete"||planStep==="review"){
      render("hidden");
      return;
    }
    if(["0","1","2","3","complete"].includes(planStep)){
      render("plan");
      return;
    }
    if(planStep!=="playing"){render("hidden");return;}
    const read=id=>scope.document.getElementById(id).textContent;
    const vals={x:read("chsh-x"),y:read("chsh-y"),a:read("chsh-a"),b:read("chsh-b"),fast:fastRound==="true"};
    let phase=({separation:"separate",ready:"separate",dealing:"dealing",answer:"answer",judging:"judging",result:"result"})[scene]||"separate";
    if(phase==="judging"&&known(vals.y))phase="reveal";
    render(phase,vals);
  }
  const api={render,sync,publicBits,summary};
  scope.ChshStage=api;
  if(typeof module==="object"&&module.exports)module.exports=api;
})(typeof globalThis!=="undefined"?globalThis:this);
