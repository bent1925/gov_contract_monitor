"use strict";
const test=require("node:test");
const assert=require("node:assert/strict");
const engine=require("../public/fulfillment.js");

const cases=[
  [{title:"Pratt and Whitney Labmaster Universal Model 175",naics:"334519"},"named","Pratt & Whitney Measurement Systems"],
  [{title:"NHCH Medi-Products MD5040V Uninterruptible Power Supply (UPS)",naics:"339112"},"named","Medi-Products"],
  [{title:"Portable Restroom Trailers (BPA)",naics:"562991"},"sanitation","PSAI operator directory"],
  [{title:"Recurring Landscaping Maintenance Services",naics:"561730"},"landscape","NALP contractor directory"],
  [{title:"Washington, DC Conference Facility Rental and Audiovisual Services"},"venue","Cvent Supplier Network"],
  [{title:"American Sign Language - Interpreter Coverage"},"interpreting","RID interpreter agency directory"],
  [{title:"National Park Service - Nuclear Lake Dam Repairs",naics:"237990"},"construction","Associated General Contractors"],
  [{title:"47--CLAMP,HOSE",naics:"332996",psc:"47"},"industrial","Ferguson Industrial"],
  [{title:"53--MOUNT,RESILIENT,WEAPON",psc:"53"},"specialized","APEX Accelerators"],
  [{title:"15--SKIN,AIRCRAFT",psc:"15"},"specialized","APEX Accelerators"],
  [{title:"58--DOCKING STATION",psc:"58"},"specialized","APEX Accelerators"],
  [{title:"N--REPLACE RADARS FOR THE R/V KIYI",psc:"N059"},"specialized","APEX Accelerators"],
  [{title:"59--CABLE ASSEMBLY,SPECIAL",psc:"59"},"specialized","APEX Accelerators"],
  [{title:"25--DISK,CLUTCH,VEHICULAR",psc:"25",agency:"DEFENSE LOGISTICS AGENCY"},"specialized","APEX Accelerators"],
  [{title:"Mysterious procurement"},"unknown","SBA Small Business Search"]
];
for(const [r,kind,name] of cases)test(r.title,()=>{
  const plan=engine.build(r);
  assert.equal(plan.kind,kind);
  assert.ok(plan.sources.some(s=>s.name===name));
  assert.ok(plan.steps.length>=2);
  assert.ok(plan.gate&&plan.checks&&plan.basis);
  assert.ok(plan.sources.every(s=>s.url.startsWith("https://")));
});
test("sole-source warning",()=>{
  const p=engine.build({title:"training",set_aside_description:"SBA Certified Women-Owned Small Business (WOSB) Program Sole Source"});
  assert.ok(p.sole);assert.match(p.gate,/do not assume open competition/);
});
test("reseller and subcontracting rules are separated",()=>{
  assert.match(engine.build({title:"office supplies",set_aside_description:"Small Business Set Aside - Total"}).gate,/nonmanufacturer/);
  assert.ok(engine.build({title:"office supplies"}).refs.some(s=>s.name.includes("nonmanufacturer")));
  assert.ok(engine.build({title:"landscaping"}).refs.some(s=>s.name.includes("subcontracting")));
});
