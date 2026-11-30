-- Les 800 demandes réservées à l'évaluation. Ne jamais s'en servir pour entraîner.
select
    doc ->> '$.id'                                   as ticket_id,
    {{ horodatage("doc ->> '$.date_creation'") }}    as date_creation_utc,
    doc ->> '$.canal'                                as canal,
    doc ->> '$.objet'                                as objet,
    doc ->> '$.texte'                                as texte
from {{ source('raw', 'jeu_de_test') }}
qualify row_number() over (partition by id order by recu_a desc) = 1
