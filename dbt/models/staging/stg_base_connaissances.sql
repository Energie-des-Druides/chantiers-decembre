-- Une ligne par fiche : conserver la réception la plus récente de chaque identifiant.
with recus as (
    select
        doc,
        row_number() over (partition by id order by recu_a desc) as rang
    from {{ source('raw', 'base_connaissances') }}
)

select
    doc ->> '$.id'          as fiche_id,
    doc ->> '$.diffusion'   as diffusion,
    doc ->> '$.statut'      as statut,
    doc ->> '$.version'     as version,
    doc ->> '$.contenu'     as contenu
from recus
where rang = 1
