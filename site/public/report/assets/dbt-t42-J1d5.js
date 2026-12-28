import{Ar as e,Cr as t,Gr as n,Jr as r,Or as i,Wr as a,Yr as o,_i as s,br as c,qr as l,ti as u,vi as d,yi as f,yr as p}from"./index-fn4zKC41.js";import{t as m}from"./csv-DBak6uTP.js";async function h(e,t,i){let c=async(t,n)=>({sqlName:t,columns:n,csv:m(await e.query(`SELECT ${n.map(e=>s(e.name)).join(`, `)} FROM ${s(t)}`))}),u=[];for(let s of o(t.tables).order){let o=t.tables.find(e=>e.id===s);if(i||!(f(o)||o.rawSqlName)){u.push({table:o,raw:await c(o.sqlName,o.columns),sql:null});continue}let d=await a(e,o,t.tables,!0),p=l(await r(o.steps??[],d,{query:e.query,tables:t.tables,selfTableId:s}));u.push({table:o,raw:f(o)?null:await c(n(o),d.columns),sql:p})}return u}var g={TINYINT:`BIGINT`,SMALLINT:`BIGINT`,INTEGER:`BIGINT`},_=e=>typeof e==`string`?JSON.stringify(e):String(e),v=e=>e.normalize(`NFKD`).replace(/[^\w]+/g,`_`).replace(/^_+|_+$/g,``).toLowerCase(),y=e=>v(e.replace(/^tbl_/,``))||`data`,b=e=>e.replace(/\{[{%#]/g,e=>`{{ '${e}' }}`);function x(e,t){let n=b(e);for(let e of[...t].sort((e,t)=>t.length-e.length))n=n.replaceAll(s(e),`{{ ref(${d(y(e))}) }}`);return n}var S=`{# The rows that break a rule. With "allow", a small share of rows may break it. #}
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
`,C=e=>typeof e==`string`?d(e):String(e);function w(e,t,n){let r=e.allow?{allow:e.allow}:{},i=t.columns.find(t=>t.name===e.column)?.dataType===`text`;switch(e.kind){case`notEmpty`:return i||e.allow?{test:`filled`,args:{...i?{text:!0}:{},...r}}:{test:`not_null`,args:{}};case`unique`:return e.allow?{test:`no_repeats`,args:r}:{test:`unique`,args:{}};case`oneOf`:{let t=(e.values??[]).filter(e=>e!==null),n=t.every(e=>typeof e==`string`);return e.allow||!n&&t.some(e=>typeof e==`string`)?{test:`only_these`,args:{values:t.map(C),...r}}:{test:`accepted_values`,args:n?{values:t.map(e=>String(e).replace(/'/g,`''`))}:{values:t,quote:!1}}}case`inTable`:{let t=`ref('${y(n.tables.find(t=>t.id===e.other.tableId).sqlName)}')`;return{test:e.allow?`found_in`:`relationships`,args:{to:t,field:s(e.other.column),...r}}}case`range`:return{test:`between`,args:{...e.min===void 0?{}:{low:e.min},...e.max===void 0?{}:{high:e.max},...r}};case`pattern`:return{test:`looks_like`,args:{pattern:e.pattern??`.*`,...r}};case`notFuture`:return{test:`not_in_the_future`,args:r};case`fresh`:return{test:`recent`,args:{days:e.days??30}};default:return{test:`enough_rows`,args:{at_least:e.min??1}}}}function T(e,t,n,r,i){let{test:a,args:o}=w(e,n,r),s=Object.entries(o),c=`rule_${String(t).padStart(2,`0`)}_${y(n.sqlName)}${e.column?`_${v(e.column)}`:``}_${a}`;return[`${i}- ${a}:`,`${i}    name: ${c}`,...s.length?[`${i}    arguments:`,...s.map(([e,t])=>`${i}      ${e}: ${Array.isArray(t)?`[${t.map(_).join(`, `)}]`:_(t)}`)]:[],`${i}    config:`,`${i}      severity: ${e.level===`stop`?`error`:`warn`}`]}function E(e,t){let n=Object.entries({owner:e?.owner,status:e?.status,sensitivity:e?.sensitivity}).filter(e=>!!e[1]);return[...e?.description?[`${t}description: ${_(e.description)}`]:[],...n.length?[`${t}config:`,`${t}  meta:`,...n.map(([e,n])=>`${t}    ${e}: ${_(n)}`)]:[]]}var D=e=>`with ${e.tables.map(e=>`${s(e.sqlName)} as (select * from {{ ref('${y(e.sqlName)}') }})`).join(`,
     `)}`;function O({name:n,model:r,tables:a,t:o}){let s=v(n).replace(/^\d+_*/,``)||`nusabi`,l=a.flatMap(e=>[e.table.sqlName,...e.raw?[e.raw.sqlName]:[]]),f={},m=[];for(let{table:e,raw:t,sql:n}of a){if(t){let n=t.columns.map(e=>`${d(e.name)}: ${d(g[e.sqlType]??e.sqlType)}`).join(`,
    `),r=t.sqlName!==e.sqlName;f[`data/${y(t.sqlName)}.csv`]=t.csv,f[`models/${r?`raw/`:``}${y(t.sqlName)}.sql`]=`select * from read_csv(
  'data/${y(t.sqlName)}.csv',
  header = true,
  allow_quoted_nulls = false,
  columns = {
    ${b(n)}
  }
)
`}n&&(f[`models/${y(e.sqlName)}.sql`]=`${x(n,l)}\n`)}let h=r.govern?.rules??[],C=r.govern?.entries??{},w=[`version: 2`,``,`models:`],O=0;for(let{table:t}of a){let n=h.filter(e=>e.tableId===t.id&&e.kind!==`measure`&&!p(e,r));w.push(`  - name: ${y(t.sqlName)}`,...E(C[e(t.id)],`    `));let a=n.filter(e=>e.kind===`rows`);a.length&&w.push(`    data_tests:`,...a.flatMap(e=>T(e,++O,t,r,`      `))),w.push(`    columns:`);for(let e of t.columns){let a=n.filter(t=>t.kind!==`rows`&&t.column===e.name);w.push(`      - name: ${_(e.name)}`,`        quote: true`,`        data_type: ${_(e.sqlType)}`,...E(C[i(t.id,e.name)],`        `)),a.length&&w.push(`        data_tests:`,...a.flatMap(e=>T(e,++O,t,r,`          `)))}}for(let e of h.filter(e=>e.kind===`measure`&&!p(e,r))){let t=r.measures.find(t=>t.id===e.measureId);try{f[`tests/rule_${String(++O).padStart(2,`0`)}_${v(t.name)||`measure`}.sql`]=`{{ config(severity = '${e.level===`stop`?`error`:`warn`}') }}\n${D(r)}\nselect * from (${b(c(e,r,``))}) as checked\nwhere bad > 0\n`}catch{m.push(t.name)}}let k=new u(r),A=new t(k.graph),j=[];for(let e of r.measures)try{let t=k.compileMeasure(e);if(t.type!==`number`)continue;j.push(`select ${j.length+1} as position, ${d(e.name)} as number, cast(x.v as double) as value from (${A.plan({keys:[],measures:[t],filters:[]}).sql}) as x(v)`)}catch{m.push(e.name)}return j.length&&(f[`models/numbers.sql`]=`${D(r)}\n${j.map(b).join(`
union all
`)}\norder by position\n`,w.push(`  - name: numbers`,`    description: ${_(o(`dbt.numbers`))}`)),f[`models/models.yml`]=`${w.join(`
`)}\n`,f[`macros/rules.sql`]=S,f[`dbt_project.yml`]=`name: ${s}\nversion: '1.0.0'\nprofile: ${s}\nrequire-dbt-version: ['>=1.10.5', '<2.0.0']\nclean-targets: [target]\nmodels:\n  ${s}:\n    +materialized: table\n`,f[`profiles.yml`]=`${s}:\n  target: local\n  outputs:\n    local:\n      type: duckdb\n      path: ${s}.duckdb\n      threads: 4\n`,f[`requirements.txt`]=`dbt-core>=1.10.5,<2
dbt-duckdb>=1.10,<2
`,f[`.gitignore`]=`target/
logs/
*.duckdb
`,f[`.github/workflows/daily.yml`]=`name: Daily data check
on:
  schedule:
    - cron: '23 22 * * *' # ${o(`dbt.cron`)}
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
`,f[`README.md`]=[`# ${n}`,``,o(`dbt.readme.what`,{tables:a.length,rules:O,numbers:j.length}),``,`## ${o(`dbt.readme.run`)}`,``,"```",`pip install -r requirements.txt`,`dbt build --profiles-dir .`,`dbt docs generate --static --profiles-dir .`,"```",``,o(`dbt.readme.after`),``,`## ${o(`dbt.readme.daily`)}`,``,o(`dbt.readme.schedule`),``,`## ${o(`dbt.readme.cloud`)}`,``,o(`dbt.readme.dialect`),``,...m.length?[o(`dbt.readme.skipped`),``,...[...new Set(m)].map(e=>`- ${e}`),``]:[]].join(`
`),f}export{g as CSV_TYPES,O as dbtProject,h as dbtTables,y as modelName};