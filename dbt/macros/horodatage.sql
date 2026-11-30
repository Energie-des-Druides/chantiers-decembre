-- Une date de l'API, quel que soit son format, ramenée en TIMESTAMP UTC (sans fuseau).
--   col         : expression texte
--   heure_paris : condition SQL vraie quand la valeur est en fait l'heure de Paris
-- Formats rencontrés : ISO avec Z, JJ/MM/AAAA HH:MM(:SS), AAAA-MM-JJ HH:MM:SS,
-- millisecondes depuis 1970.
{% macro horodatage(col, heure_paris="false") -%}
(case
    when regexp_matches({{ col }}, '^[0-9]{12,}$') then make_timestamp(cast({{ col }} as bigint) * 1000)
    when {{ heure_paris }} then timezone('UTC', timezone('Europe/Paris', {{ naif(col) }}))
    else {{ naif(col) }}
end)
{%- endmacro %}

{% macro naif(col) -%}
coalesce(
    try_strptime({{ col }}, '%Y-%m-%dT%H:%M:%SZ'),
    try_strptime({{ col }}, '%d/%m/%Y %H:%M:%S'),
    try_strptime({{ col }}, '%d/%m/%Y %H:%M'),
    try_strptime({{ col }}, '%Y-%m-%d %H:%M:%S')
)
{%- endmacro %}

-- Clé de comparaison d'un libellé : minuscules, sans accents, espaces normalisées.
{% macro cle(col) -%}
lower(strip_accents(trim(regexp_replace({{ col }}, '\s+', ' ', 'g'))))
{%- endmacro %}
