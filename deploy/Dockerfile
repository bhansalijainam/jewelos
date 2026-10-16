FROM odoo:18.0@sha256:60eb1b5006df85f900e300b6cc120d51ebd979379ee9588340adc2a84ffcd718
COPY --chown=odoo:odoo addons/ /mnt/extra-addons/
COPY --chown=odoo:odoo config/odoo.conf /etc/odoo/odoo.conf
USER odoo
