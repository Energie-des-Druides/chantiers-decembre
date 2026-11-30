-- Une ligne = un ticket (dernière version reçue).
-- Corrige les défauts connus de l'API : doublons, formats de date, heure de Paris
-- étiquetée UTC, codes de l'ancien outil, libellés mal écrits, valeurs de substitution.
with recus as (
    select doc, row_number() over (partition by id order by recu_a desc) as rang
    from {{ source('raw', 'tickets') }}
),

champs as (
    select
        doc ->> '$.id'                                              as ticket_id,
        case when (doc ->> '$.id') like 'SC-%' then 'ancien' else 'nouveau' end as outil,
        -- certaines versions de l'API renvoient created_at au lieu de date_creation
        coalesce(doc ->> '$.date_creation', doc ->> '$.created_at') as date_creation_brute,
        doc ->> '$.date_premiere_reponse'                           as date_premiere_reponse_brute,
        doc ->> '$.date_cloture'                                    as date_cloture_brute,
        doc ->> '$.date_maj'                                        as date_maj_brute,
        {{ cle("doc ->> '$.canal'") }}                              as canal_cle,
        doc ->> '$.client_id'                                       as client_id_brut,
        doc ->> '$.agent_id'                                        as agent_id_brut,
        doc ->> '$.objet'                                           as objet_brut,
        doc ->> '$.texte'                                           as texte,
        {{ cle("doc ->> '$.categorie'") }}                          as categorie_cle,
        {{ cle("doc ->> '$.urgence'") }}                            as urgence_cle,
        {{ cle("doc ->> '$.statut'") }}                             as statut_cle,
        lower(doc ->> '$.resolu_premier_contact')                   as resolu_brut,
        doc ->> '$.note_satisfaction'                               as note_brute,
        try_cast(doc ->> '$.nb_echanges' as integer)                as nb_echanges
    from recus
    where rang = 1
),

normalise as (
    select
        *,
        case canal_cle
            when 'formulaire' then 'web' when 'mail' then 'email'
            when 'tel' then 'telephone' else canal_cle
        end as canal
    from champs
)

select
    n.ticket_id,
    n.outil,
    n.canal,
    -- ancien outil : heure de Paris sans fuseau ; nouvel outil, téléphone : heure de Paris suffixée Z
    {{ horodatage("n.date_creation_brute", "n.outil = 'ancien' or (n.canal = 'telephone' and n.date_creation_brute like '%Z')") }}
                                                                    as date_creation_utc,
    {{ horodatage("n.date_premiere_reponse_brute", "n.outil = 'ancien'") }} as date_premiere_reponse_utc,
    {{ horodatage("n.date_cloture_brute", "n.outil = 'ancien'") }}  as date_cloture_utc,
    {{ horodatage("n.date_maj_brute") }}                            as date_maj_utc,
    case when regexp_matches(n.client_id_brut, '^C[0-9]{6}$') then n.client_id_brut end as client_id,
    n.client_id_brut = 'C000000'                                    as est_test,
    case when n.agent_id_brut like 'AG-%' then n.agent_id_brut end as agent_id,
    case when trim(n.objet_brut) in ('', '-', 'N/A', '(sans objet)') then null else n.objet_brut end as objet,
    n.texte,
    c.categorie,
    case n.urgence_cle
        when '1' then 'haute' when '2' then 'normale' when '3' then 'basse'
        when 'haute' then 'haute' when 'normale' then 'normale' when 'basse' then 'basse'
    end                                                             as urgence,
    case n.statut_cle
        when 'cloture' then 'clos' when 'en cours' then 'en_cours' when 'en attente' then 'en_attente_client'
        else n.statut_cle
    end                                                             as statut,
    case n.resolu_brut when 'oui' then true when 'true' then true when 'non' then false when 'false' then false end
                                                                    as resolu_premier_contact,
    case when try_cast(n.note_brute as integer) between 1 and 5 then try_cast(n.note_brute as integer) end
                                                                    as note_satisfaction,
    n.nb_echanges
from normalise n
left join {{ ref('ref_categories') }} c on {{ cle('c.categorie') }} = n.categorie_cle
