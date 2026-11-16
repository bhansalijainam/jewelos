FROM odoo:18.0@sha256:60eb1b5006df85f900e300b6cc120d51ebd979379ee9588340adc2a84ffcd718
COPY --chown=odoo:odoo addons/ /mnt/extra-addons/
COPY --chown=odoo:odoo config/odoo.conf /etc/odoo/odoo.conf
COPY --chown=odoo:odoo scripts/demo_seed.py deploy/hosted_entrypoint.py /opt/jewelos/
USER odoo
EXPOSE 8069
# Hosted demo launcher (Render/Railway/any Docker PaaS). Local compose and the
# devcontainer override this command, so their behavior is unchanged.
CMD ["python3", "/opt/jewelos/hosted_entrypoint.py"]
