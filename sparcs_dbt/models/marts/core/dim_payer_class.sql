-- Payer class dimension. Grain: one row per payer_class.
select payer_class, description, sort_order
from {{ ref('payer_classes') }}
