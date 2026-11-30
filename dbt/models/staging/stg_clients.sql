-- Une ligne = un client du référentiel. Coordonnées normalisées.
-- personne_id regroupe les doublons créés lors d'un déménagement (même personne, nouvel id).
with recus as (
    select doc, row_number() over (partition by id order by recu_a desc) as rang
    from {{ source('raw', 'clients') }}
),

c as (
    select
        doc ->> '$.id'                                        as client_id,
        nullif(doc ->> '$.civilite', '')                      as civilite,
        doc ->> '$.nom'                                       as nom,
        doc ->> '$.prenom'                                    as prenom,
        doc ->> '$.raison_sociale'                            as raison_sociale,
        nullif(lower(trim(doc ->> '$.email')), '')            as email,
        regexp_replace(regexp_replace(doc ->> '$.telephone', '^\+33', '0'), '[^0-9]', '', 'g') as telephone,
        doc ->> '$.adresse'                                   as adresse,
        doc ->> '$.code_postal'                               as code_postal,
        doc ->> '$.commune'                                   as commune_brute,
        doc ->> '$.pdl'                                       as pdl,
        doc ->> '$.offre'                                     as offre,
        try_cast(doc ->> '$.date_souscription' as date)       as date_souscription,
        doc ->> '$.type'                                      as type_client,
        cast(doc ->> '$.producteur_solaire' as boolean)       as producteur_solaire
    from recus
    where rang = 1
)

select
    *,
    -- commune comparable (« CARHAIX-PLOUGUER », « Carhaix-Plouguer » et « Carhaix-Plouguér » se rejoignent)
    {{ cle('commune_brute') }}                                as commune_cle,
    client_id = 'C000000'                                     as est_test,
    -- même nom, même prénom, même email ET même téléphone : les homonymes ont parfois le même email
    min(client_id) over (partition by lower(nom), lower(prenom), coalesce(email, ''), telephone) as personne_id
from c
