-- Les tables vont dans le schéma demandé (staging, marts…), sans préfixe « main_ ».
{% macro generate_schema_name(custom_schema_name, node) -%}
    {{ custom_schema_name or target.schema }}
{%- endmacro %}
