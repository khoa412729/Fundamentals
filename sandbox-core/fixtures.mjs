// Synthetic reference scenarios, not existing canonical campaigns.
const common=["advance","schedule","resolve","cancel","fact","actor","actorUpdate","relation","thread","threadUpdate","event","memory","history","commitment","roll","evaluate"];
const fixture=(id,genre,cadences,resources)=>({id,version:"1",setting:{genre},cadences,resources,allowedOps:[...common,...(Object.keys(resources).length?["ledger","resource"]:[])],bindingOps:["commitment"]});
const prison=fixture("institution","institutional management",["week"],{cash:{unit:"USD cents",initial:100000,min:0}});
const esports=fixture("esports","competitive team management",["match","month"],{budget:{unit:"USD cents",initial:50000,min:0}});
const explore=fixture("exploration","personal exploration",["day"],{});
export {prison,esports,explore};
