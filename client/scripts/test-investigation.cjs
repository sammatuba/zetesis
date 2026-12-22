// Validate graph/bounds in the browser module without any application or provider call.
const ts=require('typescript'),fs=require('node:fs'),path=require('node:path'),Module=require('node:module'),assert=require('node:assert/strict');
const filename=path.resolve(__dirname,'../src/lib/investigation.ts'),m=new Module(filename,module);m.filename=filename;m.paths=Module._nodeModulePaths(path.dirname(filename));
m._compile(ts.transpileModule(fs.readFileSync(filename,'utf8'),{compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022}}).outputText,filename);
const {validateInvestigation,emptyInvestigation,downloadInvestigation,reviewEvidence}=m.exports;
validateInvestigation(emptyInvestigation());
for(const update of [{version:true},{version:2},{unexpected:1}])assert.throws(()=>validateInvestigation({...emptyInvestigation(),...update}));
const claim={id:'40000000-0000-4000-8000-000000000001',statement:'Conditional',reasoning:'',caveats:'',archived:false};
let doc=emptyInvestigation();doc.claims=[claim];validateInvestigation(doc);doc.claims.push(claim);assert.throws(()=>validateInvestigation(doc));
doc=emptyInvestigation();doc.case.question='文'.repeat(20001);assert.throws(()=>validateInvestigation(doc));
doc=emptyInvestigation();doc.claims=Array.from({length:34},(_,i)=>({...claim,id:require('node:crypto').randomUUID(),reasoning:'文'.repeat(20000)}));assert.throws(()=>validateInvestigation(doc));
doc=emptyInvestigation();doc.manuscript.sections=[{id:require('node:crypto').randomUUID(),title:'Draft',blocks:[{id:require('node:crypto').randomUUID(),kind:'paragraph',text:'Authored',claim_ids:[claim.id],finding_ids:[],provenance:{kind:'human'},dependency_pins:{}}]}];assert.throws(()=>validateInvestigation(doc));
// A review is offered only where the server would accept it: cited findings and the unarchived findings behind a cited claim.
{
 const F=['a','b','c'],anchored={kind:'anchored'},finding=(id,source=anchored,archived=false)=>({id,source,archived});
 const block=(finding_ids,claim_ids=[])=>({finding_ids,claim_ids});
 const evidence=(findings,b,{relations=[],claims=[{id:'k',archived:false}],status={a:'current',b:'current',c:'current'}}={})=>reviewEvidence({findings,claims,relations:relations.map(finding_id=>({claim_id:'k',finding_id}))},b,status);
 const all=F.map(id=>finding(id));
 assert.deepEqual(evidence(all,block(['a','b'])),{ready:true,findingId:undefined});
 assert.equal(evidence([finding('a',{kind:'unbound'})],block(['a']),{status:{a:'unbound'}}).findingId,'a');
 assert.equal(evidence([finding('a')],block(['a']),{status:{a:'unbound'}}).ready,true,'bound since the last save: the server decides');
 for(const status of ['source_changed','unavailable'])assert.equal(evidence(all,block(['a','b']),{status:{a:'current',b:status}}).findingId,'b');
 assert.equal(evidence([finding('a',anchored,true)],block(['a'])).findingId,'a','a cited finding that is archived');
 assert.equal(evidence([finding('a'),finding('b',{kind:'unbound'})],block(['a'],['k']),{relations:['b']}).findingId,'b','evidence behind the claim counts');
 assert.equal(evidence([finding('a'),finding('b',{kind:'unbound'},true)],block(['a'],['k']),{relations:['b']}).ready,true,'archived evidence behind a claim does not');
 assert.deepEqual(evidence(all,block([],['k']),{claims:[{id:'k',archived:true}]}),{ready:false,findingId:undefined});
}
// Offline recovery never embeds captured source text or bibliography.
doc=emptyInvestigation();doc.findings=[{id:require('node:crypto').randomUUID(),label:'Authored label',observed_result:'',author_interpretation:'',our_interpretation:'',setup:{model:'',task:'',training:'',intervention:'',evaluation:'',other:''},limitations:'',archived:false,source:{kind:'anchored',paper_id:require('node:crypto').randomUUID(),start_line:1,end_line:1,quote:'PRIVATE CAPTURE',title:'PRIVATE TITLE',source_sha256:'0'.repeat(64),quote_sha256:'0'.repeat(64)}}];
doc.manuscript.sections=[{id:require('node:crypto').randomUUID(),title:'Quotes',blocks:[{id:require('node:crypto').randomUUID(),kind:'source_quote',text:'',claim_ids:[],finding_ids:[doc.findings[0].id],provenance:{kind:'assembled'},dependency_pins:{},quote_snapshot:structuredClone(doc.findings[0].source)}]}];
let blob;global.URL.createObjectURL=value=>(blob=value,'blob:test');global.URL.revokeObjectURL=()=>{};global.window={document:{createElement:()=>({click(){}})}};
downloadInvestigation(doc,false);blob.text().then(text=>{assert.ok(!text.includes('PRIVATE CAPTURE'));assert.ok(!text.includes('PRIVATE TITLE'));assert.equal(JSON.parse(text).saved,false);console.log('Client strict graph, Unicode bounds and offline recovery redaction passed.');}).catch(error=>{console.error(error);process.exitCode=1;});
