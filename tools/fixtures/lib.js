const LIBMETA={name:"PoE2 builds",title:"PoE2 builds",search:"test",lede:"Your builds."};
const LIB=[{slug:"x0",name:"Build 0",cls:"Witch",asc:"Infernalist",tags:["Minions"],buttons:1,endgame:{mapDps:185209,life:2126,es:3978},url:"https://example.com/g0",pobCode:"P0",added:"2026-12-15"}];
for(let i=1;i<6;i++)LIB.push({...LIB[0],slug:"x"+i,name:"Build "+i,url:"https://example.com/g"+i});
LIB.push({kind:"candidates",name:"Tanky bosser",note:"3 candidates",url:"https://example.com/c"});
