var e=e=>{if(e==null)return``;let t=String(e);return t===``?`""`:/[",\n\r]/.test(t)?`"${t.replace(/"/g,`""`)}"`:t},t=t=>[t.columns,...t.rows].map(t=>t.map(e).join(`,`)).join(`\r
`)+`\r
`;export{t};