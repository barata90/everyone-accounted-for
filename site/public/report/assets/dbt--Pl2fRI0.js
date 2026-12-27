import{i as e}from"./compiler-CCQb3Dzh.js";import{n as t,r as n}from"./sql-C80m-k-P.js";import{Ft as r,It as i,Mt as a,Pt as o,jt as s}from"./index-Y7fYyOgg.js";import{o as c,s as l}from"./quality-Bz6dKw1a.js";import{a as u,n as d}from"./types-lDAHfP5T.js";import{n as f}from"./planner-CRx9hTEL.js";import{u as p}from"./filters-BLbujW50.js";import{t as m}from"./csv-DBak6uTP.js";async function h(e,n,c){let l=async(n,r)=>({sqlName:n,columns:r,csv:m(await e.query(`SELECT ${r.map(e=>t(e.name)).join(`, `)} FROM ${t(n)}`))}),u=[];for(let t of i(n.tables).order){let i=n.tables.find(e=>e.id===t);if(c||!(p(i)||i.rawSqlName)){u.push({table:i,raw:await l(i.sqlName,i.columns),sql:null});continue}let d=await s(e,i,n.tables,!0),f=o(await r(i.steps??[],d,{query:e.query,tables:n.tables,selfTableId:t}));u.push({table:i,raw:p(i)?null:await l(a(i),d.columns),sql:f})}return u}var g={TINYINT:`BIGINT`,SMALLINT:`BIGINT`,INTEGER:`BIGINT`},_=e=>typeof e==`string`?JSON.stringify(e):String(e),v=e=>e.normalize(`NFKD`).replace(/[^\w]+/g,`_`).replace(/^_+|_+$/g,``).toLowerCase(),y=e=>v(e.replace(/^tbl_/,``))||`data`,b=e=>e.replace(/\{[{%#]/g,e=>`{{ '${e}' }}`);function x(e,r){let i=b(e);for(let e of[...r].sort((e,t)=>t.length-e.length))i=i.replaceAll(t(e),`{{ ref(${n(y(e))}) }}`);return i}var S=`{# The rows that break a rule. With "allow", a small share of rows may break it. #}
{% macro rows_that_break(model, condition, allow) %}
with bad as (select * from {{ model }} where {{ condition }})
select * from bad
{%- if allow %}
where (select count(*) from bad) > {{ allow }} * (select count(*) from {{ model }})
{%- endif %}
{% endmacro %}

{% test filled(model, column_name, text=false, allow=0) %}
{{ rows_that_break(model, column_name ~ " is null" ~ (" or trim(" ~ column_name ~ ") = ''" if text else ""), allow) }}
{% endtest %}

{% test no_repeats(model, column_name, allow=0) %}
{{ rows_that_break(model, column_name ~ " in (select " ~ column_name ~ " from " ~ model ~ " group by 1 having count(*) > 1)", allow) }}
{% endtest %}

{% test only_these(model, column_name, values, allow=0) %}
{{ rows_that_break(model, column_name ~ " not in (" ~ values | join(", ") ~ ")", allow) }}
{% endtest %}

{% test found_in(model, column_name, to, field, allow=0) %}
{{ rows_that_break(model, column_name ~ " is not null and " ~ column_name ~ " not in (select " ~ field ~ " from " ~ to ~ " where " ~ field ~ " is not null)", allow) }}
{% endtest %}

{% test between(model, column_name, low=none, high=none, allow=0) %}
{%- set parts = [] -%}
{%- if low is not none %}{% do parts.append(column_name ~ " < " ~ low) %}{% endif -%}
{%- if high is not none %}{% do parts.append(column_name ~ " > " ~ high) %}{% endif -%}
{{ rows_that_break(model, parts | join(" or ") or "false", allow) }}
{% endtest %}

{% test looks_like(model, column_name, pattern, allow=0) %}
{{ rows_that_break(model, column_name ~ " is not null and not regexp_full_match(cast(" ~ column_name ~ " as varchar), '" ~ pattern | replace("'", "''") ~ "')", allow) }}
{% endtest %}

{% test not_in_the_future(model, column_name, allow=0) %}
{{ rows_that_break(model, "cast(" ~ column_name ~ " as date) > current_date", allow) }}
{% endtest %}

{% test recent(model, column_name, days) %}
select max(cast({{ column_name }} as date)) as newest from {{ model }}
having newest is null or newest < current_date - {{ days }}
{% endtest %}

{% test enough_rows(model, at_least) %}
select count(*) as found from {{ model }} having found < {{ at_least }}
{% endtest %}
`,C=e=>typeof e==`string`?n(e):String(e);function w(e,n,r){let i=e.allow?{allow:e.allow}:{},a=n.columns.find(t=>t.name===e.column)?.dataType===`text`;switch(e.kind){case`notEmpty`:return a||e.allow?{test:`filled`,args:{...a?{text:!0}:{},...i}}:{test:`not_null`,args:{}};case`unique`:return e.allow?{test:`no_repeats`,args:i}:{test:`unique`,args:{}};case`oneOf`:{let t=(e.values??[]).filter(e=>e!==null),n=t.every(e=>typeof e==`string`);return e.allow||!n&&t.some(e=>typeof e==`string`)?{test:`only_these`,args:{values:t.map(C),...i}}:{test:`accepted_values`,args:n?{values:t.map(e=>String(e).replace(/'/g,`''`))}:{values:t,quote:!1}}}case`inTable`:{let n=`ref('${y(r.tables.find(t=>t.id===e.other.tableId).sqlName)}')`;return{test:e.allow?`found_in`:`relationships`,args:{to:n,field:t(e.other.column),...i}}}case`range`:return{test:`between`,args:{...e.min===void 0?{}:{low:e.min},...e.max===void 0?{}:{high:e.max},...i}};case`pattern`:return{test:`looks_like`,args:{pattern:e.pattern??`.*`,...i}};case`notFuture`:return{test:`not_in_the_future`,args:i};case`fresh`:return{test:`recent`,args:{days:e.days??30}};default:return{test:`enough_rows`,args:{at_least:e.min??1}}}}function T(e,t,n,r,i){let{test:a,args:o}=w(e,n,r),s=Object.entries(o),c=`rule_${String(t).padStart(2,`0`)}_${y(n.sqlName)}${e.column?`_${v(e.column)}`:``}_${a}`;return[`${i}- ${a}:`,`${i}    name: ${c}`,...s.length?[`${i}    arguments:`,...s.map(([e,t])=>`${i}      ${e}: ${Array.isArray(t)?`[${t.map(_).join(`, `)}]`:_(t)}`)]:[],`${i}    config:`,`${i}      severity: ${e.level===`stop`?`error`:`warn`}`]}function E(e,t){let n=Object.entries({owner:e?.owner,status:e?.status,sensitivity:e?.sensitivity}).filter(e=>!!e[1]);return[...e?.description?[`${t}description: ${_(e.description)}`]:[],...n.length?[`${t}config:`,`${t}  meta:`,...n.map(([e,n])=>`${t}    ${e}: ${_(n)}`)]:[]]}var D=e=>`with ${e.tables.map(e=>`${t(e.sqlName)} as (select * from {{ ref('${y(e.sqlName)}') }})`).join(`,
     `)}`;function O({name:t,model:r,tables:i,t:a}){let o=v(t).replace(/^\d+_*/,``)||`nusabi`,s=i.flatMap(e=>[e.table.sqlName,...e.raw?[e.raw.sqlName]:[]]),p={},m=[];for(let{table:e,raw:t,sql:r}of i){if(t){let r=t.columns.map(e=>`${n(e.name)}: ${n(g[e.sqlType]??e.sqlType)}`).join(`,
    `),i=t.sqlName!==e.sqlName;p[`data/${y(t.sqlName)}.csv`]=t.csv,p[`models/${i?`raw/`:``}${y(t.sqlName)}.sql`]=`select * from read_csv(
  'data/${y(t.sqlName)}.csv',
  header = true,
  allow_quoted_nulls = false,
  columns = {
    ${b(r)}
  }
)
`}r&&(p[`models/${y(e.sqlName)}.sql`]=`${x(r,s)}\n`)}let h=r.govern?.rules??[],C=r.govern?.entries??{},w=[`version: 2`,``,`models:`],O=0;for(let{table:e}of i){let t=h.filter(t=>t.tableId===e.id&&t.kind!==`measure`&&!c(t,r));w.push(`  - name: ${y(e.sqlName)}`,...E(C[u(e.id)],`    `));let n=t.filter(e=>e.kind===`rows`);n.length&&w.push(`    data_tests:`,...n.flatMap(t=>T(t,++O,e,r,`      `))),w.push(`    columns:`);for(let n of e.columns){let i=t.filter(e=>e.kind!==`rows`&&e.column===n.name);w.push(`      - name: ${_(n.name)}`,`        quote: true`,`        data_type: ${_(n.sqlType)}`,...E(C[d(e.id,n.name)],`        `)),i.length&&w.push(`        data_tests:`,...i.flatMap(t=>T(t,++O,e,r,`          `)))}}for(let e of h.filter(e=>e.kind===`measure`&&!c(e,r))){let t=r.measures.find(t=>t.id===e.measureId);try{p[`tests/rule_${String(++O).padStart(2,`0`)}_${v(t.name)||`measure`}.sql`]=`{{ config(severity = '${e.level===`stop`?`error`:`warn`}') }}\n${D(r)}\nselect * from (${b(l(e,r,``))}) as checked\nwhere bad > 0\n`}catch{m.push(t.name)}}let k=new e(r),A=new f(k.graph),j=[];for(let e of r.measures)try{let t=k.compileMeasure(e);if(t.type!==`number`)continue;j.push(`select ${j.length+1} as position, ${n(e.name)} as number, cast(x.v as double) as value from (${A.plan({keys:[],measures:[t],filters:[]}).sql}) as x(v)`)}catch{m.push(e.name)}return j.length&&(p[`models/numbers.sql`]=`${D(r)}\n${j.map(b).join(`
union all
`)}\norder by position\n`,w.push(`  - name: numbers`,`    description: ${_(a(`dbt.numbers`))}`)),p[`models/models.yml`]=`${w.join(`
`)}\n`,p[`macros/rules.sql`]=S,p[`dbt_project.yml`]=`name: ${o}\nversion: '1.0.0'\nprofile: ${o}\nrequire-dbt-version: ['>=1.10.5', '<2.0.0']\nclean-targets: [target]\nmodels:\n  ${o}:\n    +materialized: table\n`,p[`profiles.yml`]=`${o}:\n  target: local\n  outputs:\n    local:\n      type: duckdb\n      path: ${o}.duckdb\n      threads: 4\n`,p[`requirements.txt`]=`dbt-core>=1.10.5,<2
dbt-duckdb>=1.10,<2
`,p[`.gitignore`]=`target/
logs/
*.duckdb
`,p[`.github/workflows/daily.yml`]=`name: Daily data check
on:
  schedule:
    - cron: '23 22 * * *' # ${a(`dbt.cron`)}
  push:
  workflow_dispatch:
permissions:
  contents: read
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-python@v7
        with:
          python-version: '3.13'
      - run: pip install -r requirements.txt
      - run: dbt build --profiles-dir .
      - run: dbt docs generate --static --profiles-dir .
        if: always()
      - uses: actions/upload-artifact@v7
        if: always()
        with:
          name: documentation
          path: target/static_index.html
`,p[`README.md`]=[`# ${t}`,``,a(`dbt.readme.what`,{tables:i.length,rules:O,numbers:j.length}),``,`## ${a(`dbt.readme.run`)}`,``,"```",`pip install -r requirements.txt`,`dbt build --profiles-dir .`,`dbt docs generate --static --profiles-dir .`,"```",``,a(`dbt.readme.after`),``,`## ${a(`dbt.readme.daily`)}`,``,a(`dbt.readme.schedule`),``,`## ${a(`dbt.readme.cloud`)}`,``,a(`dbt.readme.dialect`),``,...m.length?[a(`dbt.readme.skipped`),``,...[...new Set(m)].map(e=>`- ${e}`),``]:[]].join(`
`),p}export{g as CSV_TYPES,O as dbtProject,h as dbtTables,y as modelName};