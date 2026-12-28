"use strict";
const assert=require("node:assert/strict");
class Node {
 constructor(tag){this.tagName=tag;this.className="";this.textContent="";this.dataset={};this.attrs={};this.children=[];this.style={setProperty(n,v){this[n]=v;}};}
 append(...nodes){this.children.push(...nodes);}
 replaceChildren(...nodes){this.children=nodes;}
 setAttribute(k,v){this.attrs[k]=v;}
}
global.document={createElement:tag=>new Node(tag)};
global.window={};
require("../assets/js/chsh-measurement-view.js");
const api=global.window.ChshQvis;
const a=new Node("div"),b=new Node("div"),corr=new Node("div");
const list=(root,predicate)=>[...(predicate(root)?[root]:[]),...root.children.flatMap(n=>list(n,predicate))];
const text=root=>[root.textContent,...root.children.flatMap(n=>text(n))].filter(t=>t);
api.renderInstrument(a,{party:"Alice",question:0,angle:22.5,bit:null});
api.renderInstrument(b,{party:"Bob",private:true,question:1,angle:-22.5,bit:1});
const privateDom=JSON.stringify(b);
assert(!privateDom.includes("-22.5"));
assert(!privateDom.includes("Question 1"));
assert(!list(b,n=>n.dataset.lit==="true").length);
assert(text(b).includes("Question & setting private"));
api.renderInstrument(a,{party:"Alice",question:0,angle:22.5,bit:0});
api.renderInstrument(b,{party:"Bob",question:1,angle:-22.5,bit:1});
assert.deepEqual(list(a,n=>n.dataset.lit==="true").map(n=>n.textContent),["0"]);
assert.deepEqual(list(b,n=>n.dataset.lit==="true").map(n=>n.textContent),["1"]);
assert(text(b).includes("Measured answer: 1"));
api.renderInstrument(a,{party:"Alice",question:0,angle:0,bit:null,inputQubit:true});
api.renderInstrument(b,{party:"Bob",private:true,question:1,angle:-22.5,bit:1,inputQubit:true});
assert.equal(list(a,n=>n.className==="chsh-journey-input").length,1);
assert.equal(list(b,n=>n.className==="chsh-journey-input").length,1);
assert.equal(list(b,n=>n.dataset.lit==="true").length,0);
api.renderInstrument(a,{party:"Alice",question:0,angle:0,bit:0,inputQubit:false});
assert.equal(list(a,n=>n.className==="chsh-journey-input").length,0);
assert.equal(list(a,n=>n.className==="chsh-journey-input-slot").length,1);
api.renderCorrelation(corr,{pMatch:.5,needDifferent:true,counts:{"00":28,"01":22,"10":23,"11":27}});
const sample=text(corr);
assert(sample.includes("Match 55"));
assert(sample.includes("Differ 45"));
assert(sample.includes("0: 51%"));
assert(sample.includes("1: 49%"));
assert(sample.some(t=>t.includes("Predicted chance of winning: ")));
assert(sample.includes("50%"));
api.renderCorrelation(corr,{pMatch:.8535533905932737,needDifferent:false});
assert(text(corr).includes("Match 85.4%"));
assert(!text(corr).includes("Sampled"));
console.log("Qvis DOM unit checks passed: private masking, detectors, exact marginal labels, sample counts, expected probability.");
