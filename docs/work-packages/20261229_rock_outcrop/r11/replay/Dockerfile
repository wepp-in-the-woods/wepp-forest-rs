FROM wepppy-forest-rosetta:mju4od
LABEL org.opencontainers.image.title="WEPPpy R11 isolated qualification"
COPY py312/ /workdir/wepppyo3/release/linux/py312/
COPY py312/ /opt/vendor/wepppyo3/release/linux/py312/
COPY r9/ /opt/r9/
COPY soil-data-access r11-runtime.json /opt/r11/
USER root
RUN ln -s /opt/r9/forest /opt/forest
USER roger
