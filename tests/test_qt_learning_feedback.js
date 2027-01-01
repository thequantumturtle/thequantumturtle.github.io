const test=require("node:test"),assert=require("node:assert/strict");
const {contract,configured,sendFeedback,createEngagement}=require("../assets/js/qt-learning-feedback.js");
const {screens,screenFor}=require("../assets/js/chsh-engagement.js");
const context=contract({application:"chsh",version:"1.0.0",screens});
const endpoint="https://test.supabase.co/rest/v1/rpc/qt_submit_learning_feedback";
const key="sb_publishable_test_only";
const stages=["single_qubit","entangled_pair","quantum_strategy","quantum_game"];

test("all four stage screens and optional classical/intro contexts are explicitly mapped",()=>{
 const cases=[
  [{introStep:"0"},"role","intro"],[{introStep:"1"},"teammate","intro"],[{introStep:"2"},"rules","intro"],
  [{planStep:"0"},"plan_b0","classical"],[{planStep:"playing",scene:"answer"},"answer","classical"],
  [{matchView:"complete"},"complete","classical"],
  [{journeyPhase:"lesson-single"},"practice","single_qubit"],
  [{journeyPhase:"lesson-single-measuring"},"measuring","single_qubit"],
  [{journeyPhase:"lesson-receive"},"receive","entangled_pair"],
  [{journeyPhase:"lesson-practice",lessonStep:"alice-result"},"alice_revealed","entangled_pair"],
  [{journeyPhase:"lesson-practice-measuring",lessonStep:"bob-pulse"},"pair_revealed","entangled_pair"],
  [{journeyPhase:"lesson-plan"},"planner","quantum_strategy"],
  [{journeyPhase:"receive"},"receive","quantum_game"],
  [{journeyPhase:"answer"},"answer","quantum_game"],
  [{journeyPhase:"comparison"},"comparison_thousand","quantum_game"]
 ];
 for(const [data,screen,stage] of cases){
  const d={introStep:"3",matchView:data.journeyPhase?"quantum-journey":"",...data};
  assert.deepEqual(screenFor(d,"1000",false),{stage,screen});
  assert.deepEqual(context(stage,screen),{application:"chsh",version:"1.0.0",stage,screen});
 }
 assert.equal(context("single_qubit","answer"),null);
 assert.equal(context("constructor","prototype"),null);
 assert.equal(context("quantum_game","x=1"),null);
});
test("configuration fails closed; rejects secret/JWT, query strings, insecure or unrelated endpoints",()=>{
 assert.equal(configured(endpoint,key),true);
 for(const k of ["","sb_secret_test","eyJlegacy.jwt","secret"])assert.equal(configured(endpoint,k),false);
 for(const url of ["",endpoint+"?token=secret",endpoint.replace("https","http"),endpoint.replace("supabase.co","example.com"),endpoint+"/extra"])
  assert.equal(configured(url,key),false);
});
test("private submission contains only explicit context, category and comment; success needs true receipt",async()=>{
 const ctx=context("quantum_game","answer");
 let sent=0;
 await sendFeedback(endpoint,key,ctx,"confusing","  A test comment  ",async (url,options)=>{
  sent++;
  assert.equal(url,endpoint);assert.equal(options.method,"POST");
  assert.equal(options.credentials,"omit");assert.equal(options.referrerPolicy,"no-referrer");
  assert.deepEqual(JSON.parse(options.body),{p_application:"chsh",p_version:"1.0.0",p_stage:"quantum_game",p_screen:"answer",p_category:"confusing",p_comment:"A test comment"});
  return {ok:true,json:async()=>true};
 });
 assert.equal(sent,1);
 for(const response of [{ok:false,json:async()=>true},{ok:true,json:async()=>false},{ok:true,json:async()=>({success:true})}]){
  await assert.rejects(sendFeedback(endpoint,key,ctx,"other","",async()=>response));
 }
 await assert.rejects(sendFeedback(endpoint,key,ctx,"other","x".repeat(1001),async()=>{throw Error("Must not send");}));
 await assert.rejects(sendFeedback(endpoint,key,ctx,"email","",async()=>{throw Error("Must not send");}));
});
test("engagement counts unique views and committed completions, not navigation, repeated visits or private parameters",()=>{
 const events=[];
 const tracker=createEngagement({context,requiredStages:stages,emit:(...args)=>events.push(args)});
 tracker.view("intro","role");tracker.view("intro","role");
 tracker.view("single_qubit","practice");tracker.view("single_qubit","practice");
 tracker.view("quantum_strategy","planner");tracker.help("quantum_strategy","hint");tracker.help("quantum_strategy","hint");
 tracker.view("quantum_game","comparison_thousand");tracker.complete("quantum_game","comparison_thousand");
 assert.equal(events.filter(e=>e[1]==="qt_learning_complete").length,0);
 tracker.complete("single_qubit","sampled");tracker.complete("entangled_pair","pair_revealed");
 tracker.complete("quantum_strategy","agreement");tracker.complete("quantum_strategy","agreement");
 assert.equal(events.filter(e=>e[1]==="qt_learning_start").length,1);
 assert.equal(events.filter(e=>e[1]==="qt_learning_help").length,1);
 assert.equal(events.filter(e=>e[1]==="qt_stage_complete").length,4);
 assert.equal(events.filter(e=>e[1]==="qt_learning_complete").length,1);
 for(const [command,name,params] of events){
  assert.equal(command,"event");
  assert.deepEqual(Object.keys(params).sort(),["app_version","application","screen","stage"]);
  assert.ok(context(params.stage,params.screen));
  assert.ok(name.startsWith("qt_"));
 }
});
test("privacy signal suppresses engagement; a throwing or missing tracker cannot break a lesson",()=>{
 const original=Object.getOwnPropertyDescriptor(globalThis,"navigator");
 try{
  Object.defineProperty(globalThis,"navigator",{configurable:true,value:{globalPrivacyControl:true}});
  let count=0;createEngagement({context,requiredStages:stages,emit:()=>count++}).view("intro","role");
  assert.equal(count,0);
  Object.defineProperty(globalThis,"navigator",{configurable:true,value:{doNotTrack:"1"}});
  createEngagement({context,requiredStages:stages,emit:()=>count++}).view("intro","role");
  assert.equal(count,0);
  Object.defineProperty(globalThis,"navigator",{configurable:true,value:{}});
  assert.doesNotThrow(()=>createEngagement({context,requiredStages:stages,emit:()=>{throw Error("blocked");}}).view("intro","role"));
  assert.doesNotThrow(()=>createEngagement({context,requiredStages:stages}).view("intro","role"));
 }finally{if(original)Object.defineProperty(globalThis,"navigator",original);else delete globalThis.navigator;}
});
