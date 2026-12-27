import{i as e}from"./types-BT3-3jHg.js";import{i as t,n}from"./sql-C80m-k-P.js";import{a as r}from"./filters-DUkejI_6.js";var i=3.5,a=.6745,o=1.253314;function s(e){let t=Number(e?.threshold),n=Number.isFinite(t)?Math.min(10,Math.max(1,t)):i,r=Math.round(Number(e?.window)),a=Number.isFinite(r)?Math.min(51,Math.max(3,r)):5;return a%2==0&&(a+=a===51?-1:1),{threshold:n,window:a}}function c(e,t){let n=t.map(e=>`CAST(${e} AS BIGINT)`);switch(e){case`month`:return`(${n[0]} * 12 + ${n[1]} - 1)`;case`quarter`:return`(${n[0]} * 4 + ${n[1]} - 1)`;case`year`:return n[0];case`day`:return`date_diff('day', DATE '1970-01-01', CAST(${t[0]} AS DATE))`}}function l(e){return e===`month`?12:e===`quarter`?4:null}function u(e,t){return`CASE WHEN ${e} > 0 THEN ${e} / ${a} WHEN ${t} > 0 THEN ${t} * ${o} ELSE 0 END`}function d(e,t){return`CASE WHEN ${e} > 0 THEN 'mad' WHEN ${t} > 0 THEN 'meanad' ELSE 'zero' END`}function f(e){return`CAST(${t(e)} AS DOUBLE)`}function p(e){if(!e.ordinalColumn)throw Error(`PlannedQuery tanpa kolom ordinal`);return n(e.ordinalColumn)}function m(e){let{base:t,options:r}=e,i=p(t),a=t.keyColumns.map((e,t)=>`k${t}`),o=t.keyColumns.map((e,t)=>`${n(e)} AS k${t}`),s=n(t.measureColumns[e.measureIndex]),m=a.length?a.map(e=>`${e} IS NULL`).join(` OR `):`FALSE`,h=(r.window-1)/2,g=f(r.threshold),_=e.period?c(e.period,a):`CAST(NULL AS BIGINT)`,v=l(e.period),y=a.map(e=>`res.${e}`);return`WITH src AS (
${t.sql}
),
all_rows AS (
  SELECT ${i} AS ord, ${[...o,`CAST(${s} AS DOUBLE) AS y`].join(`, `)} FROM src
),
pts AS (
  SELECT row_number() OVER (ORDER BY ord) AS i, ${[...a,`y`].join(`, `)}, ${_} AS pidx
  FROM all_rows WHERE NOT (${m}) AND y IS NOT NULL
),
win AS (
  SELECT *,
    median(y) OVER (ORDER BY i ROWS BETWEEN ${h} PRECEDING AND ${h} FOLLOWING) AS mm,
    lag(y) OVER (ORDER BY i) AS prev_y,
    lag(pidx) OVER (ORDER BY i) AS prev_pidx
  FROM pts
),
res AS (SELECT *, y - mm AS r, y - prev_y AS d FROM win),
rc AS (SELECT median(r) AS c_r, median(d) AS c_d, count(*) AS n, count(d) AS n_d FROM res),
rs AS (
  SELECT median(abs(r - c_r)) AS mad_r, avg(abs(r - c_r)) AS meanad_r, median(abs(d - c_d)) AS mad_d, avg(abs(d - c_d)) AS meanad_d
  FROM res CROSS JOIN rc
),
sc AS (
  SELECT rc.*, rs.mad_r, rs.mad_d,
    ${u(`rs.mad_r`,`rs.meanad_r`)} AS s_r, ${d(`rs.mad_r`,`rs.meanad_r`)} AS kind_r,
    ${u(`rs.mad_d`,`rs.meanad_d`)} AS s_d, ${d(`rs.mad_d`,`rs.meanad_d`)} AS kind_d
  FROM rc CROSS JOIN rs
),
bk AS (SELECT count(*) AS bk_rows, CASE WHEN count(*) = 1 THEN max(y) END AS bk_y FROM all_rows WHERE ${m}),
scored AS (
  SELECT res.*, sc.*, bk.*,
    CASE WHEN sc.s_r > 0 THEN (res.r - sc.c_r) / sc.s_r ELSE 0 END AS z,
    CASE WHEN res.d IS NULL THEN NULL WHEN sc.s_d > 0 THEN (res.d - sc.c_d) / sc.s_d ELSE 0 END AS z_d
  FROM res CROSS JOIN sc CROSS JOIN bk
)
SELECT res.i, ${y.length?`${y.join(`, `)}, `:``}res.y,
  res.mm + res.c_r AS expected,
  res.mm + res.c_r - ${g} * res.s_r AS lower,
  res.mm + res.c_r + ${g} * res.s_r AS upper,
  res.z,
  CASE WHEN res.n >= 10 AND res.z > ${g} THEN 1 WHEN res.n >= 10 AND res.z < -${g} THEN -1 ELSE 0 END AS anomaly,
  res.prev_y, res.d AS delta,
  CASE WHEN res.prev_y IS NOT NULL AND res.prev_y <> 0 THEN res.d / abs(res.prev_y) END AS pct,
  res.z_d,
  CASE WHEN res.n >= 10 AND res.z_d > ${g} THEN 1 WHEN res.n >= 10 AND res.z_d < -${g} THEN -1 ELSE 0 END AS big,
  res.pidx - res.prev_pidx - 1 AS gap,
  ${v?`ly.y`:`CAST(NULL AS DOUBLE)`} AS ly_y,
  res.n, res.c_r, res.mad_r, res.s_r, res.kind_r, res.n_d, res.c_d, res.mad_d, res.s_d, res.kind_d, res.bk_rows, res.bk_y
FROM scored AS res${v?`\nLEFT JOIN pts AS ly ON ly.pidx = res.pidx - ${v}`:``}
ORDER BY res.i`}var h=e=>typeof e==`number`?e:typeof e==`string`&&e.trim()!==``&&Number.isFinite(Number(e))?Number(e):null,g=e=>h(e)===1?1:h(e)===-1?-1:null,_=e=>e===`mad`||e===`meanad`?e:`zero`;function v(e,t){let n=e.columns.indexOf(t);if(n<0)throw Error(`kolom ${t} tidak ada`);return n}function y(e,t){let n=t=>v(e,t),r={i:n(`i`),y:n(`y`),expected:n(`expected`),lower:n(`lower`),upper:n(`upper`),z:n(`z`),anomaly:n(`anomaly`),prev:n(`prev_y`),delta:n(`delta`),pct:n(`pct`),zd:n(`z_d`),big:n(`big`),gap:n(`gap`),ly:n(`ly_y`)},i=e.rows.map(e=>({index:h(e[r.i])??0,keys:Array.from({length:t},(t,r)=>e[n(`k${r}`)]??null),value:h(e[r.y])??0,expected:h(e[r.expected])??0,lower:h(e[r.lower])??0,upper:h(e[r.upper])??0,z:h(e[r.z])??0,anomaly:g(e[r.anomaly]),prev:h(e[r.prev]),delta:h(e[r.delta]),pct:h(e[r.pct]),zDelta:h(e[r.zd]),bigChange:g(e[r.big]),gap:h(e[r.gap]),lastYear:h(e[r.ly])})),a=e.rows[0],o=(e,t,r,i,o)=>a?{n:h(a[n(e)])??0,center:h(a[n(t)]),mad:h(a[n(r)]),scale:h(a[n(i)])??0,kind:_(a[n(o)])}:{n:0,center:null,mad:null,scale:0,kind:`zero`},s=o(`n`,`c_r`,`mad_r`,`s_r`,`kind_r`);return{points:i,residual:s,change:o(`n_d`,`c_d`,`mad_d`,`s_d`,`kind_d`),enough:s.n>=10,blankKeyRows:a?h(a[n(`bk_rows`)])??0:0,blankKeyValue:a?h(a[n(`bk_y`)]):null}}function b(e,t,r){let i=e.keyColumns.map((e,t)=>`k${t}`),a=e.keyColumns.map((e,t)=>`${n(e)} AS k${t}`),o=n(e.measureColumns[t]),s=f(r.threshold);return`WITH src AS (
${e.sql}
),
pts AS (SELECT ${[...a,`CAST(${o} AS DOUBLE) AS y`].join(`, `)} FROM src),
v AS (SELECT * FROM pts WHERE y IS NOT NULL),
c AS (SELECT median(y) AS c, count(*) AS n FROM v),
s AS (SELECT median(abs(y - c)) AS mad, avg(abs(y - c)) AS meanad FROM v CROSS JOIN c),
sc AS (SELECT c.*, s.mad, ${u(`s.mad`,`s.meanad`)} AS s, ${d(`s.mad`,`s.meanad`)} AS kind FROM c CROSS JOIN s),
scored AS (SELECT v.*, sc.*, CASE WHEN sc.s > 0 THEN (v.y - sc.c) / sc.s ELSE 0 END AS z FROM v CROSS JOIN sc)
SELECT ${i.length?`${i.join(`, `)}, `:``}y, z,
  CASE WHEN n >= 5 AND z > ${s} THEN 1 WHEN n >= 5 AND z < -${s} THEN -1 ELSE 0 END AS outlier,
  n, c, mad, s, kind, (SELECT count(*) FROM src) AS src_rows
FROM scored
ORDER BY abs(z) DESC, y DESC, ${i.map(e=>`${e} ASC NULLS LAST`).join(`, `)||`1`}`}function x(e,t){let n=t=>v(e,t),r=e.rows.map(e=>({keys:Array.from({length:t},(t,r)=>e[n(`k${r}`)]??null),value:h(e[n(`y`)])??0,z:h(e[n(`z`)])??0,outlier:g(e[n(`outlier`)])})),i=e.rows[0],a=i?{n:h(i[n(`n`)])??0,center:h(i[n(`c`)]),mad:h(i[n(`mad`)]),scale:h(i[n(`s`)])??0,kind:_(i[n(`kind`)])}:{n:0,center:null,mad:null,scale:0,kind:`zero`};return{values:r,summary:a,enough:a.n>=5,sourceRows:i?h(i[n(`src_rows`)])??0:0}}function S(e,t,i,a,o){let s=e.keyColumns,c=n(s[i]),l=n(e.measureColumns[t]),u=t=>{let a=[];for(let o=0;o<i;o++){let i=r(t[o]??null,e.keyTypes[o]??`text`);if(i===null)return null;a.push(`${n(s[o])} IS NOT DISTINCT FROM ${i}`)}return a.join(` AND `)||`TRUE`},d=u(a),f=u(o);return!d||!f?null:`WITH src AS (
${e.sql}
),
a AS (SELECT ${c} AS dkey, CAST(${l} AS DOUBLE) AS y FROM src WHERE ${d}),
b AS (SELECT ${c} AS dkey, CAST(${l} AS DOUBLE) AS y FROM src WHERE ${f}),
j AS (
  SELECT COALESCE(a.dkey, b.dkey) AS dkey, a.y AS ya, b.y AS yb, COALESCE(b.y, 0) - COALESCE(a.y, 0) AS delta
  FROM a FULL OUTER JOIN b ON a.dkey IS NOT DISTINCT FROM b.dkey
)
SELECT dkey, ya, yb, delta, sum(delta) OVER () AS sum_delta, count(*) OVER () AS n, (SELECT count(*) FROM src) AS src_rows
FROM j
ORDER BY delta DESC, dkey ASC NULLS LAST`}function C(e){let t=t=>v(e,t),n=e.rows.map(e=>({key:e[t(`dkey`)]??null,from:h(e[t(`ya`)]),to:h(e[t(`yb`)]),delta:h(e[t(`delta`)])??0})),r=e.rows[0];return{rows:n,sumDelta:r?h(r[t(`sum_delta`)])??0:0,sourceRows:r?h(r[t(`src_rows`)])??0:0}}var w=5e3,T=1e3,E=5e4,D={series:`series`,total:`total`,category:`cat:`,contribution:`contrib:`},O=`anomaly`,k=e=>Array.from({length:e},(e,t)=>({kind:`key`,index:t,dir:`asc`}));function A(e,t,n,r,i,a){let o=e.plan(t,[n],r,{sort:k(t.length),ordinal:!0,limit:5001});return{...o,sql:m({base:o,measureIndex:0,options:i,period:a})}}var j={year:0,quarter:1,month:2,day:3},M={year:`year`,quarter:`quarter`,month:`month`,day:`day`};function N(e,t){if(t)return t;let n=e[0];if(!n||n.kind!==`column`)return`month`;let r=null;for(let t of e)t.kind===`column`&&t.tableId===n.tableId&&t.column===n.column&&t.datePart&&(r===null||j[t.datePart]>j[r])&&(r=t.datePart);return r?M[r]:`month`}function P(t,n,r){let i=n[0];if(!i||i.kind!==`column`)return null;let a={kind:`column`,tableId:i.tableId,column:i.column},o=t.resolve(a);if(!e(o.dataType))return{keys:[t.resolve(i)],column:o,grain:null};let s=N(n,r),c=e=>t.resolve({...a,datePart:e});switch(s){case`year`:return{keys:[c(`year`)],column:o,grain:s,period:`year`};case`quarter`:return{keys:[c(`year`),c(`quarter`)],column:o,grain:s,period:`quarter`};case`month`:return{keys:[c(`year`),c(`month`)],column:o,grain:s,period:`month`};case`day`:return{keys:[o],column:o,grain:s,...o.dataType===`date`?{period:`day`}:{}}}}function F(e,t){return`${D.contribution}${e}@${JSON.stringify([t.from.keys,t.to.keys])}`}function I(e,t){let n=e.points;if(n.length<2)return null;if(t){let e=JSON.stringify(t),r=n.findIndex(t=>JSON.stringify(t.keys)===e);if(r>=1)return{from:n[r-1],to:n[r],focused:!0}}return{from:n[n.length-2],to:n[n.length-1],focused:!1}}function L(e,t,n,r,i,a,o){let c=t.options.insight,l=s(c),u=P(e,t.fields.axis??[],c?.grain),d={};return d[D.total]=e.plan([],[r],a),u&&(d[D.series]=A(e,u.keys,r,a,l,u.period)),i.forEach((t,n)=>{let i=e.plan([t],[r],a,{sort:k(1),limit:1001});d[`${D.category}${n}`]={...i,sql:b(i,0,l)}}),{plans:d,info:{measure:n,time:u,dims:i,options:l,focus:o},followUp:t=>{let n=t[D.series];if(!u||!n||!i.length)return{};let s=I(y(n,u.keys.length),o);if(!s||s.to.value===s.from.value)return{};let c={};return i.forEach((t,n)=>{let i=e.plan([...u.keys,t],[r],a,{sort:k(u.keys.length+1),limit:50001}),o=S(i,0,u.keys.length,s.from.keys,s.to.keys);o&&(c[F(n,s)]={...i,sql:o})}),c}}}export{w as a,I as c,i as d,x as f,s as h,E as i,L as l,y as m,D as n,F as o,C as p,T as r,N as s,O as t,A as u};