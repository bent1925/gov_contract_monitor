/* Category-level, evidence-limited fulfillment suggestions. No vendor match or quote is asserted. */
(function(root){
  "use strict";
  const createEngine = function createFulfillmentEngine(){
  const sources={
    thomas:{name:"Thomasnet",url:"https://www.thomasnet.com/suppliers",note:"Manufacturer and distributor directory."},
    grainger:{name:"Grainger",url:"https://www.grainger.com/",note:"Commercial maintenance, supplies and equipment catalog."},
    fastenal:{name:"Fastenal",url:"https://www.fastenal.com/product/Fasteners?categoryId=600000",note:"Commercial fastener catalog."},
    ferguson:{name:"Ferguson Industrial",url:"https://www.fergusonindustrial.com/products/",note:"Commercial pipe, valves and fittings."},
    motion:{name:"Motion",url:"https://www.motion.com/cms/industry/equipment-machinery",note:"Commercial machinery and maintenance parts."},
    digikey:{name:"DigiKey",url:"https://www.digikey.com/en/",note:"Authorized commercial electronics distributor."},
    sba:{name:"SBA Small Business Search",url:"https://search.certifications.sba.gov/",note:"Find companies by capability, location and certification."},
    apex:{name:"APEX Accelerators",url:"https://www.apexaccelerators.us/",note:"No-cost government contracting guidance; not a supplier."},
    rules:{name:"SBA subcontracting guidance",url:"https://www.sba.gov/counseling/prime-and-subcontracting/",note:"Check applicable performance and subcontracting rules."},
    nonmanufacturer:{name:"FAR nonmanufacturer rule",url:"https://www.acquisition.gov/node/32011/printable/print",note:"Review if buying and reselling rather than manufacturing."},
    landscape:{name:"NALP contractor directory",url:"https://www.landscapeprofessionals.org/LP/LP/About/Landscape_Contractor_Directory.aspx",note:"Landscape maintenance companies."},
    sanitation:{name:"PSAI operator directory",url:"https://community.psai.org/operator-directory",note:"Portable restroom and sanitation operators."},
    pool:{name:"PHTA company directory",url:"https://portal.phta.org/Directories/Company-Directory",note:"Pool service and management companies."},
    hvac:{name:"ACCA contractor directory",url:"https://hvac-contractors.acca.org/locator",note:"HVAC contractors; verify commercial capabilities."},
    water:{name:"AWWA Sourcebook",url:"https://www.awwa.org/awwa-sourcebook/",note:"Water-system suppliers and consultants."},
    construction:{name:"Associated General Contractors",url:"https://www.agc.org/",note:"Local chapters can help identify qualified contractors."},
    venue:{name:"Cvent Supplier Network",url:"https://www.cvent.com/en/event-marketing-management/cvent-supplier-network",note:"Find conference venues and request proposals."},
    lease:{name:"LoopNet",url:"https://www.loopnet.com/",note:"Commercial property listings and brokers."},
    gsa:{name:"GSA lease guide",url:"https://www.gsa.gov/real-estate/realty-and-lease-acquisition/how-to-compete-for-a-gsa-lease",note:"Federal leasing process and requirements."},
    interpreter:{name:"RID interpreter agency directory",url:"https://myaccount.rid.org/Public/Search/Interpreter.aspx",note:"Find member interpreting agencies by location."},
    medip:{name:"Medi-Products",url:"https://mediproducts.net/reassurance-series",note:"Manufacturer named in the notice; ask about the specific model."},
    arjo:{name:"Arjo patient handling",url:"https://www.arjo.com/en-us/products/patient-handling/ceiling-lift-solutions/ceiling-lifts/",note:"Example manufacturer; check the required lift type and approved brands."},
    labmaster:{name:"Pratt & Whitney Measurement Systems",url:"https://www.prattandwhitney.com/products/LabMaster_Universal_Length_Comparator/",note:"Manufacturer page for the named LabMaster Model 175."},
    awards:{name:"USAspending award search",url:"https://www.usaspending.gov/search",note:"Research prior awards by agency or NAICS; not a quote."}
  };
  const plan=(kind,label,basis,route,keys,steps,checks,mode)=>({kind,label,basis,route,sources:keys.map(k=>sources[k]),steps,checks,mode});
  const industrial=(label,keys,scope)=>plan("industrial",label,"Title / product category","Buy from a commercial distributor only if the solicitation permits it.",keys,
    ["Read the notice and identify the exact manufacturer part number, specification and quantity.","Request a written quote matching the requirements, including delivery, documentation and availability."],
    scope+" Catalog matches are unverified; do not substitute without written authorization.","goods");
  const service=(kind,label,keys,route,steps,checks)=>plan(kind,label,"Title / service category",route,keys,steps,checks,"service");
  const specialized=()=>plan("specialized","Specification needed","Specialized or sensitive item; title is insufficient.","Review the official notice with an experienced qualified contractor. No supplier recommendation from metadata alone.",["apex"],
    ["Confirm the solicitation's scope, required qualifications and whether it is appropriate for your business.","Do not pursue this listing without the applicable approvals and a qualified reviewer."],
    "Specialized, controlled or safety-critical procurements may require approvals; do not assume commercial equivalents.","review");
  const uncertain=()=>plan("unknown","Scope needed","Available title and codes do not identify the exact requirement.","Read the statement of work or specifications first.",["sba","awards"],
    ["Determine what must actually be delivered, where and by when.","Look for businesses with documented experience in that scope; get a written quote or work plan only after verifying eligibility."],
    "No specific vendor, feasibility or price can be inferred from the metadata.","review");
  function classify(r){
    const t=String(r.title||"").toLowerCase();
    const n=String(r.naics||"");
    const p=String(r.psc||"").toUpperCase();
    const agency=String(r.agency||"").toLowerCase();
    // Never turn sensitive, tactical or safety-critical notice titles into a supplier list.
    const sensitive=/\b(weapon\w*|ammunition|munitions?|missiles?|explosiv\w*|firearm\w*|torpedo\w*|aircra?f?t?\w*|airc|aerospace|helicopter\w*|gyro\w*|radars?|antenna\w*|tactical|combat|spike strip|tire defla\w*|threat profile|heli-vac|radio frequency|ballistic|fire control|nuclear)\b/.test(t.replace(/nuclear lake dam/g,"lake dam"));
    const restrictedPSC=/^(10|11|12|13|14|15|16|17|18|19|58)(?:\d{2})?$/.test(p);
    if(sensitive||restrictedPSC||/^3364|^336992|^332994|^334511/.test(n)||/\b(cable assembly,special|cable assembly,radio|wiring harness|back[s]?hell|cowl ant|detection,ionization|detector,ionization)\b/.test(t))return specialized();
    // Explicit manufacturer/model names are stronger evidence than NAICS.
    if(/labmaster.*(?:model\s*)?175/.test(t))return plan("named","Named measuring instrument","Manufacturer and model in title","Request a quote from the named manufacturer or authorized dealer.",["labmaster"],
      ["Confirm model, configuration and any permitted equivalents in the notice.","Obtain a firm quote covering delivery, calibration, installation or training if required."],
      "The product family is verified; stock, lead time, eligibility and exact solicitation fit are not.","goods");
    if(/medi[- ]?products.*(?:ups|md5040v|power supply)/.test(t))return plan("named","Named medical UPS","Manufacturer and model in title","Ask the named manufacturer for an exact-model quote or authorized distributor.",["medip"],
      ["Confirm the model, quantity, required documentation and warranty in the official notice.","Request a manufacturer quote including shipment, required installation or service and delivery timing."],
      "No technical substitution or installation recommendation; have qualified personnel verify the requirements.","goods");
    if(/\b(patient lifts?|patient handling)\b/.test(t))return plan("medical","Medical equipment","Title category","Use a qualified medical-equipment dealer or manufacturer authorized for the required product.",["arjo","sba"],
      ["Check lift type, required model, quantity and installation or training obligations.","Obtain manufacturer-backed quotes and confirm required safety documentation and servicing."],
      "The named manufacturer is an example, not a match. Do not substitute or install equipment without qualified review.","goods");
    if(/lease of office space|request for lease proposals|office space lease/.test(t)||/^531120/.test(n))return service("lease","Property lease",["lease","gsa"],"Work with a property owner or authorized broker.",
      ["Read the requested location boundaries, space, accessibility and build-out requirements.","Identify a qualifying property and obtain owner authorization, availability and written commercial terms before submitting."],
      "Confirm whether you can legally offer the property; do not assume a brokerage arrangement satisfies the solicitation.");
    if(/conference facility|conference venue|meeting space|audiovisual services|event venue/.test(t))return service("venue","Conference / event venue",["venue","sba"],"Coordinate a venue and its event-services team.",
      ["Request written proposals for the exact dates and location, capacity, rooms and audiovisual scope.","Confirm availability, cancellation terms, all fees and who performs each required service."],
      "Do not reserve or commit funds before the contract and cancellation exposure are clear.");
    if(/portable restroom|restroom trailers?|portable toilet|portable sanitation/.test(t)||n==="562991")return service("sanitation","Portable sanitation",["sanitation","sba"],"Work with a local portable sanitation operator if the solicitation allows it.",
      ["Confirm locations, rental period, equipment type and servicing frequency.","Request a firm quote including delivery, collection, cleaning, disposal and standby charges."],
      "Verify permits, insurance, disposal obligations and staffing/subcontracting requirements.");
    if(/landscap|grounds maintenance|lawn care|mowing/.test(t)||n==="561730")return service("landscape","Landscaping",["landscape","sba"],"Perform the work or team with a qualified local landscaper.",
      ["Confirm acreage, locations, frequency, season, equipment and performance standards.","Get a site-based labor and equipment quote, including insurance and required service coverage."],
      "Confirm staffing, licenses if required, and limits on subcontracting.");
    if(/pool maintenance|pool service|swimming pool/.test(t))return service("pool","Pool maintenance",["pool","sba"],"Use a qualified local commercial pool-service provider if allowed.",
      ["Review site, service frequency, qualifications and reporting requirements.","Request a written recurring service quote with labor, supplies and required coverage."],
      "Use qualified operators; verify licenses, insurance and applicable health/safety requirements.");
    if(/water system maintenance|water treatment|wastewater|water quality/.test(t)||n==="221310")return service("water","Water-system service",["water","sba"],"Engage an experienced water-system service company.",
      ["Review the statement of work for sites, required credentials, tests and maintenance frequency.","Get a written service proposal covering labor, equipment, reporting and required coverage."],
      "Qualified personnel must handle regulated and safety-critical work.");
    if(/cooling towers?|heater exchange|heat exchanger repair|hvac|air conditioning|boiler repair|refrigeration/.test(t)||n==="238220")return service("hvac","Mechanical / HVAC service",["hvac","sba"],"Perform with qualified technicians or team with a commercial mechanical contractor.",
      ["Confirm equipment, required credentials, site conditions and service intervals.","Request an itemized quote for labor, parts, travel and required documentation."],
      "Check licensing, safety, insurance, site access and subcontracting requirements.");
    if(/dam repairs?|building repairs?|renovation|construction|roofing|restroom.*repair/.test(t)||/^23/.test(n))return service("construction","Construction / repair",["construction","sba"],"Use an experienced general contractor or eligible specialty trades.",
      ["Review drawings, scope and site-visit requirements; have a qualified contractor estimate the job.","Obtain itemized trade quotes, schedule, insurance and any required bonds."],
      "This may require a licensed contractor, past performance, permits, bonding and actual self-performance.");
    if(/sign language|interpreter coverage|interpretation services|translation services/.test(t)||n==="541930")return service("interpreting","Language services",["interpreter","sba"],"Provide qualified interpreters or work with a credentialed agency.",
      ["Confirm language, certification, coverage hours, on-site or remote requirements and backup coverage.","Get a written staffing proposal and rate quote covering all required shifts and travel."],
      "Do not assume any interpreter is qualified; verify credentials and performance obligations.");
    if(/workforce development|training|knowledge management|administrative assistant|logistics analyst|customs coordinator|consulting|staffing|administrative support/.test(t)||/^54|^611/.test(n))return service("professional","Professional services",["sba","awards"],"Deliver the work with qualified staff or form an eligible team.",
      ["Translate the statement of work into roles, qualifications, deliverables and required hours.","Identify candidates or experienced firms and obtain a staffing plan with rates and availability."],
      "Check past performance, clearance or certification if required, and subcontracting limits.");
    if(/office supplies|stationery|furniture|janitorial supplies|cleaning supplies|paper products/.test(t)||/^(337|424120|424130|453210|459410)/.test(n))return industrial("Commercial supplies",["grainger","thomas"],"Verify the exact products, packaging, quantity and domestic-origin requirements, if any.");
    // Stock-item titles can support a category-level lead, never a part match.
    if(/^25(?:\d{2})?$/.test(p)&&/defense|military|dla/.test(agency))return specialized();
    if(/wire rope|hoist|caster,|eye hook|material handling/.test(t))return industrial("Commercial material handling",["grainger","thomas"],"Confirm load ratings, certification, inspection and exact specifications with a qualified supplier.");
    if(/pipe|hose|tube|tubing|valve|coupling|elbow|strainer|steam trap|expansion joint|clamp,|clamp\W* hose/.test(t)&&!/electrical|radio|vehicle/.test(t))return industrial("Commercial piping / fittings",["ferguson","thomas"],"Use commercial catalogs only if the full notice establishes a standard, non-controlled item.");
    if(/\b(nut|bolt|washer|fastener|gasket|seal|bracket|retainer|sheet,metal|sheet metal)\b/.test(t))return industrial("Commercial hardware",["fastenal","grainger"],"Verify exact material, standard, dimensions and approved-source requirements; no inferred equivalence.");
    if(/pump|filter element|compressor|gear|motor|actuator|bearing|cylinder assembly/.test(t)&&!/^25/.test(p))return industrial("Commercial machinery parts",["motion","thomas"],"Confirm the application and exact approved part; no substitutions for proprietary or safety-critical components.");
    if(/capacitor|relay|connector|switch|lamp,incandescent/.test(t)&&!/\b(radio|special|power,e|radio f|receptacle,e)\b/.test(t))return industrial("Commercial electronic components",["digikey","thomas"],"Only consider catalog sourcing for an unrestricted commercial part with exact traceability; the title alone cannot establish that.");
    if(/^\d{2}--/.test(t)||/^\d{2}$/.test(p))return specialized();
    if(/^72|^56|^81|^48|^49/.test(n))return service("service","Commercial services",["sba","awards"],"Find qualified service providers based on the full scope and location.",
      ["Identify the required tasks, sites, staffing and qualifications.","Obtain written coverage and pricing from capable providers, if teaming is allowed."],"Confirm required licenses, access and subcontracting obligations.");
    return uncertain();
  }
  function build(r){
    const result=classify(r);
    const restriction=String(r.set_aside_description||r.set_aside||"").trim();
    const setAside=restriction&&!/^(no set aside used|none|not specified|n\/a|no set-aside|unrestricted)$/i.test(restriction);
    const sole=/sole source/i.test(restriction);
    let gate=sole?"Sole-source notice: do not assume open competition; confirm the acquisition method.":setAside?"Set-aside: confirm eligibility and required self-performance/nonmanufacturer rules before teaming or reselling.":"Check eligibility, SAM registration, required clauses and permitted sourcing in the official notice.";
    const refs=result.mode==="goods"?[sources.nonmanufacturer]:result.mode==="service"?[sources.rules]:[];
    return {...result,gate,refs,sole,location:[r.state,r.country].filter(Boolean).join(", ")};
  }
  return {build,sources};
};
  const engine=createEngine();
  if(typeof module==="object" && module.exports) module.exports=engine;
  else root.ContractFulfillment=engine;
})(typeof globalThis!=="undefined"?globalThis:this);
