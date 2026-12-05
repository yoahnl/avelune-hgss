async function readJson(path, expression="JSON.parse(FILE_CONTENT)") {
 const r=await tools.mcp__context_mode__ctx_execute_file({path,language:"javascript",code:"console.log('RESULT_START'+JSON.stringify("+expression+"))"});
 const s=r.content.filter(x=>x.type==="text").map(x=>x.text).join("\n");
 return JSON.parse(s.slice(s.lastIndexOf("RESULT_START")+12).trim());
}
async function writeJson(path,value) {
 return tools.apply_patch("*** Begin Patch\n*** Add File: "+path+"\n+"+JSON.stringify(value,null,2).replace(/\n/g,"\n+")+"\n*** End Patch");
}
async function submitBatch(ids,index) {
 const root=load("productionRoot");
 const batch=await readJson(root+"/revised-generation-plan.json","JSON.parse(FILE_CONTENT).filter(x=>"+JSON.stringify(ids)+".includes(x.id))");
 for(const item of batch){
  if(item.id!=="hgss-design-99"){item.aspectRatio="3:4";item.prompt=item.prompt.replace("on a square canvas","on a portrait canvas");}
  const u=load("correctedUrls").find(x=>x.name.endsWith(item.id+"-reference.png"));
  if(u){item.imageUrls=[u.url];item.reference.path=u.name;}
 }
 const compiled=await Promise.all(batch.map(x=>tools.mcp__codex_apps__picsart_picsart_film_compile_prompt({kind:"edit",model:"muse-image-1.0",stylePrefix:"Official Pokémon HeartGold SoulSilver illustrated character artwork, thin dark outlines, flat colours, simple cel shading.",scene:x.prompt,filmConstraints:["Each cell contains exactly one human head and shoulders against a completely blank pure-white background. Omit hands, held objects, vehicles, Pokemon creatures, scenery, other people and visual effects.","Keep the original natural age, depicted facial features and costume. Use the natural human bust proportions of official HGSS artwork. The sprite supplies identity and costume, not tiny overworld body proportions. The neutral expression has relaxed eyebrows and a calm closed mouth. The happy expression has a visibly cheerful smile.","Leave at least 8 percent of each cell height completely white above the highest hair or hat point. The complete hairstyle fits well inside the canvas. Keep generous white gaps between all portraits."]})));
 for(let i=0;i<batch.length;i++){if(compiled[i].isError||!compiled[i].structuredContent?.prompt)throw new Error("Prompt compile failed");batch[i].prompt=compiled[i].structuredContent.prompt;batch[i].promptToken=compiled[i].structuredContent.promptToken;}
 const quotes=await Promise.all(batch.map(x=>tools.mcp__codex_apps__picsart_picsart_preflight({model:"muse-image-1.0",params:{prompt:x.prompt,imageUrls:x.imageUrls,aspectRatio:x.aspectRatio}})));
 if(!quotes.every(x=>x.structuredContent?.valid&&x.structuredContent.credits===1))throw new Error("Unexpected price: "+JSON.stringify(quotes));
 const r=await tools.mcp__codex_apps__picsart_picsart_generate({model:"muse-image-1.0",items:batch.map(x=>({label:x.label,prompt:x.prompt,imageUrls:x.imageUrls,aspectRatio:x.aspectRatio})),count:1,async:true,folderUid:"f42d510f-4f4c-4293-916b-a22aec9f6c79",saveToDrive:false,title:"HGSS — expressions, lot "+index});
 const receipt=r.structuredContent??r;
 const data={index,model:"muse-image-1.0",batch,quotes:quotes.map(x=>x.structuredContent),receipt};
 store("batch:"+index,data);await writeJson(root+"/retry-batch-"+index+".json",data);
 text({batch:index,ids:batch.map(x=>x.id),status:receipt.status,jobs:receipt.jobs?.length,error:r.isError});
}
async function finishBatch(index) {
 const root=load("productionRoot"),data=load("batch:"+index);
 if(data.reviewManifest){return data.reviewManifest;}
 const rs=await Promise.all(data.receipt.jobs.map(async(job,i)=>{
 const r=await tools.mcp__codex_apps__picsart_picsart_job_status({job,model:data.model,waitSeconds:20});return {designId:data.batch[i].id,result:r.structuredContent??r};
 }));
 data.results=rs;store("batch:"+index,data);await writeJson(root+"/retry-batch-"+index+".json",data);
 if(rs.some(x=>!["COMPLETED","FAILED","CANCELED"].includes(x.result.status))){text({batch:index,status:rs.map(x=>({id:x.designId,status:x.result.status}))});return null;}
 const success=rs.filter(x=>x.result.status==="COMPLETED");
 if(success.length){
 const drive=await tools.mcp__codex_apps__picsart_picsart_drive_upload({files:success.map(x=>({name:x.designId+"-expressions"+(data.outputSuffix??"-muse-v1.webp"),type:"image",url:x.result.url})),folderUid:"f42d510f-4f4c-4293-916b-a22aec9f6c79"});
 data.drive=drive.structuredContent;
 data.reviewManifest=success.map(x=>{const item=data.batch.find(y=>y.id===x.designId);return {id:item.id,label:item.label,model:data.model,sourcePath:root+"/"+item.id+(data.outputSuffix??"-muse-v1.webp"),referencePaths:[item.reference.path],...(item.headerFraction?{headerFraction:item.headerFraction}:{})};});
 await writeJson(root+"/review-batch-"+index+".json",data.reviewManifest);
 const downloads=await Promise.all(data.reviewManifest.map(x=>tools.exec_command({cmd:"curl --fail --silent --show-error --location --output '"+x.sourcePath+"' '"+success.find(y=>y.designId===x.id).result.url+"'",max_output_tokens:100})));
 if(downloads.some(x=>x.exit_code!==0))throw new Error("Download failed");
 const review=await tools.exec_command({cmd:"/Users/karim/Library/Caches/AveluneQA/caves-hgss-python/bin/python '"+root+"/review-expression-batch.py' '"+root+"/review-batch-"+index+".json'",max_output_tokens:100});
 if(review.exit_code!==0)throw new Error("Review board failed");
 }
 store("batch:"+index,data);await writeJson(root+"/retry-batch-"+index+".json",data);
 text({batch:index,completed:success.length,failed:rs.filter(x=>x.result.status!=="COMPLETED").map(x=>({id:x.designId,failure:x.result.failure}))});
 if(data.reviewManifest)image((await tools.view_image({path:root+"/review-batch-"+index+".jpg"})).image_url);
 return data.reviewManifest??[];
}


async function acceptBatch(index,exclude=[]) {
 const root=load("productionRoot"),data=load("batch:"+index);
 let current=load("selectedRetrySheets")??[];
 const portraits=load("retryPortraits")??[];
 const fresh=data.reviewManifest.filter(x=>!exclude.includes(x.id)&&!portraits.some(p=>p.designId===x.id));
 if(!fresh.length)return;
 await writeJson(root+"/cut-next-"+index+".json",fresh);
 const results=await Promise.all(fresh.map(async item=>{
  const r=await tools.exec_command({cmd:"/Users/karim/Library/Caches/AveluneQA/caves-hgss-python/bin/python '"+root+"/cut-expression-batch.py' '"+root+"/cut-next-"+index+".json' --design '"+item.id+"'",max_output_tokens:12000});
  if(r.exit_code!==0)return {item,error:r.output};
  return {item,files:JSON.parse(r.output)};
 }));
 for(const r of results){
  if(r.files){portraits.push(...r.files);if(!current.some(x=>x.id===r.item.id))current.push(r.item);}
  else {current=current.filter(x=>x.id!==r.item.id);text({cutFailure:r.item.id,error:r.error});}
 }
 store("retryPortraits",portraits);store("selectedRetrySheets",current);
 await writeJson(root+"/retry-portraits.json",portraits);await writeJson(root+"/selected-retry-sheets.json",current);
 data.visualReview={selected:results.filter(x=>x.files).map(x=>x.item.id),excluded:exclude,cutFailures:results.filter(x=>x.error).map(x=>({id:x.item.id,error:x.error}))};
 await writeJson(root+"/retry-batch-"+index+".json",data);
 text({selectedDesigns:current.length,portraits:portraits.length});
}

async function submitRepair(ids,index) {
 const root=load("productionRoot");const batch=await readJson(root+"/revised-generation-plan.json","JSON.parse(FILE_CONTENT).filter(x=>"+JSON.stringify(ids)+".includes(x.id))");
 for(const item of batch){
  const anchor=load("repairAnchorUrls").find(x=>x.name.endsWith(item.id+".png"));
  if(!anchor)throw new Error("Missing repair anchor "+item.id);
  const original=load("correctedUrls").find(x=>x.name.endsWith(item.id+"-reference.png"))?.url??item.imageUrls[0];
  const compiled=await tools.mcp__codex_apps__picsart_picsart_film_compile_prompt({kind:"edit",model:"picsart-flux-2-klein",stylePrefix:"Official Pokémon HeartGold SoulSilver illustrated character artwork, thin dark outlines, flat colours and simple cel shading.",scene:"Create a facial-expression sheet of "+item.label+". Image 1 is a clean working close-up of this same character. Image 2 is the original game design. Preserve that exact face, hairstyle and costume. Exactly nine separate front-facing head-and-shoulders portraits in a three-column by three-row grid. Keep each full hairstyle and shoulders safely inside its cell with large white margins. Top row: neutral relaxed eyebrows and closed mouth; happy smile; surprised wide eyes and open round mouth. Middle row: worried raised inner eyebrows; serious determined eyes; puzzled one raised eyebrow. Bottom row: very angry furrowed brows and gritted teeth; sad downcast eyes; confident smile. Vary only facial expression. Plain white background. Same head size and identity throughout. No labels, borders, hands, props, creatures or extra people.",images:[{n:1,job:"Working face and illustration reference, with complete hair."},{n:2,job:"Original HGSS identity and costume reference."}]});
  if(compiled.isError)throw new Error("Compile failed");item.prompt=compiled.structuredContent.prompt;item.imageUrls=[anchor.url,original];
 }
 const quotes=await Promise.all(batch.map(x=>tools.mcp__codex_apps__picsart_picsart_preflight({model:"picsart-flux-2-klein",params:{prompt:x.prompt,imageUrls:x.imageUrls,aspectRatio:"1:1"}})));
 if(!quotes.every(x=>x.structuredContent?.valid&&x.structuredContent.credits===0))throw new Error("Unexpected repair quote");
 const r=await tools.mcp__codex_apps__picsart_picsart_generate({model:"picsart-flux-2-klein",items:batch.map(x=>({label:x.label,prompt:x.prompt,imageUrls:x.imageUrls,aspectRatio:"1:1"})),count:1,async:true,folderUid:"f42d510f-4f4c-4293-916b-a22aec9f6c79",saveToDrive:false,title:"HGSS — correction des cadrages"});
 const d={index,model:"picsart-flux-2-klein",batch,quotes:quotes.map(x=>x.structuredContent),receipt:r.structuredContent??r,outputSuffix:"-repair-v2.jpg"};
 store("batch:"+index,d);await writeJson(root+"/retry-batch-"+index+".json",d);text({batch:index,jobs:d.receipt.jobs?.length,status:d.receipt.status});
}
