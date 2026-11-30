-- Signale les tickets clos avant d'avoir été créés (erreur de saisie). Avertissement : on ne
-- les efface pas, on les exclut des calculs de délai et on les signale au producteur.
{{ config(severity='warn') }}
select ticket_id, date_creation_utc, date_cloture_utc
from {{ ref('stg_tickets') }}
where date_cloture_utc < date_creation_utc
