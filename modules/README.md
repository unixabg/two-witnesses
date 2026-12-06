# modules/ - what a board does with the mesh

Each module is one folder here: `modules/<name>/` with its `module.yml`, its
ESP-IDF component `tw_mod_<name>/` (with a `Kconfig`: it appears in
`make menuconfig`), and (stage 5, to come) its Python plug-in `host/`. The
design, the ids, and what a module may and may not do: ../docs/MODULES.md.

    make modules          the modules found, and which this configuration has
    make check-modules    refuse clashes (ids, names, kinds, keys, pins, airtime)

| id | module | |
|---|---|---|
| 1 | csi | CSI sensing: measurement records, movement scores, detections |
| 2 | mic | an I2S microphone: sound level and sudden sounds once a second, never audio (mic/README.md) |
