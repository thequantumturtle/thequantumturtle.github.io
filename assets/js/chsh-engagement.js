/* Only public, fixed screen identifiers cross the telemetry boundary.
   Never copy game state, question/answer bits, angles, scores or DOM text. */
(function(global){
"use strict";
const screens={
 intro:["role","teammate","rules"],
 classical:["plan_b0","plan_b1","plan_a0","plan_a1","plan_ready","separate","deal","answer","referee","result","complete","review"],
 single_qubit:["practice","measuring","sampled"],
 entangled_pair:["receive","fresh_pair","alice_measuring","alice_revealed","bob_measuring","pair_revealed","batch"],
 quantum_strategy:["planner","hint","agreement"],
 quantum_game:["receive","separate","deal","answer","measuring","result","comparison_ten","comparison_thousand"],
 advanced_lab:["discovery","quantum"]
};
const stages={
 intro:"Introduction",classical:"Classical challenge",single_qubit:"Stage 1 · Single qubit",
 entangled_pair:"Stage 2 · Entangled pair",quantum_strategy:"Stage 3 · Strategy",
 quantum_game:"Stage 4 · Quantum challenge",advanced_lab:"Advanced lab"
};
const labels={
 role:"Your role",teammate:"Meet Bob",rules:"Game rules",plan_b0:"Plan with Bob",plan_b1:"Plan with Bob",
 plan_a0:"Plan for Alice",plan_a1:"Plan for Alice",plan_ready:"Plan complete",separate:"Separation",
 deal:"Question delivery",answer:"Private question",referee:"Referee",result:"Round result",complete:"Classical result",
 review:"Review plan",practice:"Single-qubit practice",measuring:"Measurement",sampled:"Single-qubit result",
 receive:"Receive qubits",fresh_pair:"Fresh pair",alice_measuring:"Alice measuring",alice_revealed:"Alice’s result",
 bob_measuring:"Bob measuring",pair_revealed:"Pair result",batch:"Repeated measurements",planner:"Plan four settings",
 hint:"Strategy hint",agreement:"Agree on settings",comparison_ten:"10-round match",
 comparison_thousand:"1,000 fresh rounds",discovery:"Discovery lab",quantum:"Quantum lab"
};
function screenFor(data,comparisonSize,singleSampled){
 const ctx=(stage,screen)=>({stage,screen});
 if(["0","1","2"].includes(data.introStep))return ctx("intro",["role","teammate","rules"][Number(data.introStep)]);
 if(data.matchView==="quantum-journey"){
  switch(data.journeyPhase){
   case "lesson-single":return ctx("single_qubit",singleSampled?"sampled":"practice");
   case "lesson-single-measuring":return ctx("single_qubit","measuring");
   case "lesson-receive":return ctx("entangled_pair","receive");
   case "lesson-practice":case "lesson-practice-measuring":
    return ctx("entangled_pair",({"ready":"fresh_pair","alice-measuring":"alice_measuring","alice-pulse":"alice_revealed",
     "alice-result":"alice_revealed","bob-measuring":"bob_measuring","bob-pulse":"pair_revealed","pair-result":"pair_revealed",
     "batch-measuring":"batch"})[data.lessonStep]||"fresh_pair");
   case "lesson-plan":return ctx("quantum_strategy","planner");
   case "receive":return ctx("quantum_game","receive");
   case "separate":return ctx("quantum_game","separate");
   case "dealing":return ctx("quantum_game","deal");
   case "answer":return ctx("quantum_game","answer");
   case "measuring":return ctx("quantum_game","measuring");
   case "result":return ctx("quantum_game","result");
   case "comparison":return ctx("quantum_game",comparisonSize==="1000"?"comparison_thousand":"comparison_ten");
   default:return null;
  }
 }
 if(data.activeMode==="challenge"||data.activeMode==="quantum")return ctx("advanced_lab",data.activeMode==="challenge"?"discovery":"quantum");
 if(data.matchView==="complete")return ctx("classical","complete");
 const plan=({"0":"plan_b0","1":"plan_b1","2":"plan_a0","3":"plan_a1","complete":"plan_ready","review":"review"})[data.planStep];
 if(plan)return ctx("classical",plan);
 if(data.planStep==="playing")return ctx("classical",({"separation":"separate","ready":"deal","dealing":"deal","answer":"answer","judging":"referee","result":"result"})[data.scene]||"review");
 return ctx("classical","review");
}
if(typeof module==="object"&&module.exports){module.exports={screens,screenFor};return;}
const root=document.getElementById("chsh"),shared=global.QTLearningFeedback;
if(!root||!shared)return;
const context=shared.contract({application:"chsh",version:"1.0.0",screens});
const comparison=document.getElementById("chsh-quantum-comparison");
const singleNext=document.getElementById("chsh-single-next");
const current=()=>{
 const value=screenFor(root.dataset,comparison.dataset.size,!singleNext.hidden);
 return value&&context(value.stage,value.screen);
};
const engagement=shared.createEngagement({context,requiredStages:["single_qubit","entangled_pair","quantum_strategy","quantum_game"]});
global.CHSHLearning={complete:(stage,screen)=>engagement.complete(stage,screen)};
function start(){
 shared.mountFeedback(document.getElementById("qt-learning-feedback"),{
  getContext:current,describe:ctx=>stages[ctx.stage]+" · "+labels[ctx.screen]
 });
 function view(){const ctx=current();if(ctx)engagement.view(ctx.stage,ctx.screen);}
 const observer=new MutationObserver(view);
 observer.observe(root,{attributes:true,attributeFilter:["data-intro-step","data-plan-step","data-scene","data-match-view","data-active-mode","data-journey-phase","data-lesson-step"]});
 observer.observe(comparison,{attributes:true,attributeFilter:["data-size"]});
 observer.observe(singleNext,{attributes:true,attributeFilter:["hidden"]});
 document.getElementById("chsh-plan-hint").addEventListener("toggle",event=>{
  if(event.target.open&&current()?.stage==="quantum_strategy")engagement.help("quantum_strategy","hint");
 });
 view();
}
if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",start,{once:true});else start();
})(typeof window!=="undefined"?window:globalThis);
