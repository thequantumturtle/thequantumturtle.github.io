const test=require('node:test');
const assert=require('node:assert/strict');
const stage=require('../assets/js/chsh-story.js');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const makeNode=()=>({dataset:{},textContent:"",hidden:false,parentElement:{dataset:{}},attrs:{},style:{setProperty(name,val){this[name]=val;}},setAttribute(k,v){this.attrs[k]=v;}});
const nodes=new Map();
global.document={getElementById(id){if(!nodes.has(id))nodes.set(id,makeNode());return nodes.get(id);}};
const el=id=>document.getElementById(id);
const display={x:el('chsh-x'),y:el('chsh-y'),a:el('chsh-a'),b:el('chsh-b')};
const state={dataset:{introStep:"0"}};
function phase(){return el('chsh-story').dataset.phase;}
function show(scene){state.dataset.scene=scene;stage.sync(state);}
function bit(key){return el('chsh-story-'+key).textContent;}
function publicly(values){Object.keys(values).forEach(k=>display[k].textContent=String(values[k]));}
test('inline CHSH controller parses after the production Jekyll layout collapses newlines',()=>{
 // GitHub Pages' compressed HTML can put the whole inline script on one line.
 // JavaScript line comments would then consume the rest of the controller.
 const source=fs.readFileSync(path.join(__dirname,'../_pages/chsh-game.html'),'utf8');
 const script=source.match(/<script>([\s\S]*?)<\/script>/);
 assert.ok(script,'CHSH inline controller missing');
 assert.doesNotThrow(()=>new vm.Script(script[1].replace(/\r?\n\s*/g,' '),{filename:'chsh-game.compressed.js'}));
});
test('privacy filter ignores all supplied private values in any state',()=>{
 const allowed={alone:[],meet:[],referee:[],plan:[],separate:[],"quantum-receive":[],"quantum-separate":[],"quantum-dealing":[],dealing:[],answer:['x'],judging:['x','a'],reveal:['x','y','a','b'],result:['x','y','a','b']};
 for(const [state,keys] of Object.entries(allowed)){
  for(let x=0;x<2;x++)for(let y=0;y<2;y++)for(let a=0;a<2;a++)for(let b=0;b<2;b++){
   const src={x,y,a,b};const out=stage.publicBits(state,src);
   Object.entries(src).forEach(([k,v])=>assert.equal(out[k],keys.includes(k)?String(v):null,state+':'+k));
  }
 }
 assert.deepEqual(stage.publicBits('result',{x:'?',y:null,a:2,b:'leak'}),{x:null,y:null,a:null,b:null});
});
test('persistent stage runs complete private round and only shows displayed bits',()=>{
 stage.sync(state);assert.equal(phase(),'alone');
 state.dataset.introStep="1";stage.sync(state);assert.equal(phase(),'meet');
 state.dataset.introStep="2";stage.sync(state);assert.equal(phase(),'referee');
 state.dataset.introStep="3";state.dataset.planStep="0";stage.sync(state);assert.equal(phase(),'plan');
 state.dataset.planStep="complete";stage.sync(state);assert.equal(phase(),'plan');
 state.dataset.planStep="playing";show("separation");assert.equal(phase(),'separate');
 publicly({x:0,y:1,a:1,b:0});show("dealing");assert.equal(phase(),'dealing');
 for(const key of ['x','y','a','b'])assert.equal(bit(key),'Private');
 assert.equal(el('chsh-story-caption').textContent,'Delivering questions');
 publicly({x:1,y:'?',a:'?',b:'?'});show("answer");
 assert.equal(bit('x'),'1');assert.equal(bit('y'),'Private');
 assert.match(el('chsh-story').attrs['aria-label'],/Bob's question is private/);
 publicly({a:0});show("judging");
 assert.equal(bit('x'),'1');assert.equal(bit('a'),'0');assert.equal(bit('b'),'Private');
 assert.equal(el('chsh-story-fly-a').textContent,'0');
 publicly({y:0});stage.sync(state);assert.equal(phase(),'reveal');
 assert.equal(bit('y'),'0');assert.equal(bit('b'),'Private');
 publicly({b:1});stage.sync(state);assert.equal(bit('b'),'1');
 show('result');assert.equal(phase(),'result');
 assert.match(el('chsh-story-live').textContent,/Bob answers 1/);
 // Replay must clear previous public bits.
 publicly({x:'?',y:'?',a:'?',b:'?'});show('dealing');
 assert.equal(bit('y'),'Private');assert.equal(bit('b'),'Private');
 state.dataset.matchView='complete';stage.sync(state);
 assert.equal(phase(),'hidden');assert.equal(el('chsh-story').hidden,true);
 assert.equal(bit('x'),'?');assert.equal(el('chsh-story-live').textContent,'');
});
test('guided quantum stage prepares a pair, separates, delivers sealed questions and hands off to instruments',()=>{
 state.dataset.matchView='quantum-journey';
 publicly({x:1,y:1,a:1,b:0}); // Previous classical round never leaks into the quantum transition.
 for(const journeyPhase of ['receive','separate','dealing']){
  state.dataset.journeyPhase=journeyPhase;stage.sync(state);
  assert.equal(phase(),'quantum-'+journeyPhase);
  assert.equal(el('chsh-story').hidden,false);
  for(const key of ['x','y','a','b'])assert.equal(bit(key),'Private');
 }
 state.dataset.journeyPhase="lesson-receive";stage.sync(state);assert.equal(phase(),"quantum-receive");
 for(const journeyPhase of ['lesson-single','lesson-single-measuring','lesson-practice','lesson-practice-measuring','lesson-plan','answer','result','comparison']){
  state.dataset.journeyPhase=journeyPhase;stage.sync(state);
  assert.equal(phase(),'hidden');
  assert.equal(el('chsh-story').hidden,true);
  assert.equal(bit('x'),'?');
 }
 state.dataset.journeyPhase='receive';state.dataset.journeyFast='true';stage.sync(state);
 assert.equal(phase(),'quantum-receive');
 assert.equal(el('chsh-story').style['--story-flight-duration'],'.3s');
 state.dataset.matchView='';delete state.dataset.journeyPhase;delete state.dataset.journeyFast;
});
test('advanced mode hides the stage, guided replay returns it',()=>{
 state.dataset.matchView='';state.dataset.planStep='review';stage.sync(state);assert.equal(phase(),'hidden');
 state.dataset.planStep='playing';state.dataset.scene='';stage.sync(state);
 assert.equal(phase(),'separate');assert.equal(el('chsh-story').hidden,false);
});
test('first/later animations have matching fast timings',()=>{
 stage.render('dealing',{fast:false});assert.equal(el('chsh-story').style['--story-flight-duration'],'1.25s');
 stage.render('dealing',{fast:true});assert.equal(el('chsh-story').style['--story-flight-duration'],'.3s');
 stage.render('judging',{fast:false});assert.equal(el('chsh-story').style['--story-flight-duration'],'.52s');
 stage.render('judging',{fast:true});assert.equal(el('chsh-story').style['--story-flight-duration'],'.17s');
});
