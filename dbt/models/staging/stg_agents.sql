-- Une ligne = un agent du référentiel. Attention : le référentiel n'est pas forcément complet.
select
    doc ->> '$.id'                                   as agent_id,
    doc ->> '$.prenom'                               as prenom,
    doc ->> '$.nom'                                  as nom,
    doc ->> '$.equipe'                               as equipe,
    try_cast(doc ->> '$.date_arrivee' as date)       as date_arrivee,
    try_cast(doc ->> '$.date_depart' as date)        as date_depart
from {{ source('raw', 'agents') }}
qualify row_number() over (partition by id order by recu_a desc) = 1
