// Synthetic test scene, not any existing game save.
const profile=(goals,options,traits=[])=>({goals,options,traits});
const act=(id,summary,impacts,more={})=>({id,summary,kind:"routine",impacts,...more});
const actors=[
 {id:"director",name:"Director",visibility:"public",status:"working",living:profile({stability:90,change:10},[act("review","Reviews incident reports",{stability:5},{effect:{location:"office"}}),act("reform","Prepares reform proposal",{change:5})],["cautious"])},
 {id:"deputy",name:"Deputy",visibility:"public",status:"working",living:profile({stability:10,change:90},[act("review","Reviews incident reports",{stability:5}),act("reform","Prepares reform proposal",{change:5},{effect:{location:"meeting room"}})],["ambitious"])}
];
export {profile,act,actors};
