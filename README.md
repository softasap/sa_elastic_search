sa_elastic_search
=================

[![CI](https://github.com/softasap/sa_elastic_search/actions/workflows/ci.yml/badge.svg?branch=master)](https://github.com/softasap/sa_elastic_search/actions/workflows/ci.yml)

Role installs [Elasticsearch](https://www.elastic.co/elasticsearch/), the
distributed full-text document search engine, from the **official
elastic.co package repositories** (apt / yum), as a single node — suitable
for a lab box or as the base for a production cluster.

The package bundles its own JDK (since 7.x) — **no external java role or
package is needed**.

Example of usage:

Simple

```YAML

     - {
         role: "sa_elastic_search"
       }


```

Advanced

```YAML

roles:
     - {
         role: "sa_elastic_search",
         elasticsearch_family: '9.x',
         elasticsearch_version: '9.6.0',
         elasticsearch_heap_size_min: '2g',
         elasticsearch_heap_size_max: '2g',
         elasticsearch_cluster_name: 'my-cluster',
         elasticsearch_network_host: '0.0.0.0',
         elasticsearch_http_port: 9200,
         elasticsearch_security_enabled: false
       }


```

Role variables
--------------

| Variable | Default | Meaning |
|----------|---------|---------|
| `elasticsearch_family` | `'9.x'` | elastic.co repo family to track. `9.x` is the current stable line; `8.x` is in maintenance (last packages 8.19.x); `7.x` is EOL (legacy role default — do not use for new installs). |
| `elasticsearch_version` | undefined | Optional exact package pin (apt: `elasticsearch=<version>`, yum: `elasticsearch-<version>`). Undefined installs the newest package published for the family. |
| `elasticsearch_package_state` | `latest` | Package state: `latest` keeps the newest patch of the family flowing on re-runs; `present` installs without upgrading. |
| `elasticsearch_cluster_name` | `elasticsearch` | `cluster.name`. |
| `elasticsearch_node_name` | `{{ ansible_hostname }}` | `node.name`. |
| `elasticsearch_network_host` | `0.0.0.0` | `network.host` bind address. |
| `elasticsearch_http_port` | `9200` | `http.port`. |
| `elasticsearch_security_enabled` | `false` | `xpack.security.enabled` — see Security below. |
| `elasticsearch_heap_size_min` | `1g` | JVM initial heap (`-Xms`) via `/etc/elasticsearch/jvm.options.d/heap.options`. |
| `elasticsearch_heap_size_max` | `1g` | JVM maximum heap (`-Xmx`) via the same drop-in. |

The role manages `/etc/elasticsearch/elasticsearch.yml` and the heap
drop-in; a config change restarts the service via handler.

Security
--------

**Lab default (`elasticsearch_security_enabled: false`):** the node
serves plain `http://<host>:9200` with no TLS and no authentication.
Combined with `discovery.type: single-node` (which the role sets, putting
the node into development mode) this is the pragmatic single-node lab
setup: no certificates, no bootstrap checks, no enrollment dance. **Do
not expose such a node to untrusted networks** — everything on the port
is anonymous.

**Production guidance (`elasticsearch_security_enabled: true`):**
Elasticsearch auto-configuration then generates a CA, node certificates
and the `elastic` user password on first start; credentials/config land
under `/etc/elasticsearch/certs` and the initial password is written to
the Elasticsearch logs (`grep "Password" /var/log/elasticsearch/...` on
first boot) — capture it and change the password immediately. For a real
cluster you will also want to replace the role's `discovery.type:
single-node` with proper discovery wiring, raise
`vm.max_map_count` to at least `262144` on the host
(`sysctl -w vm.max_map_count=262144`, persisted via
`/etc/sysctl.d/`), keep min/max heap equal and sized to ~50% of RAM
(up to ~30GB), and review the
[Elasticsearch security basics](https://www.elastic.co/guide/en/elasticsearch/reference/current/security-basics.html).

License context (fact, not a blocker): Elasticsearch is source-available
under the SSPL / Elastic License 2.0 for recent versions, with AGPLv3
added as an option in 2024 — review whether that fits your usage.

Usage with ansible galaxy workflow
----------------------------------

If you installed the `sa_elastic_search` role using the command


`
   ansible-galaxy install softasap.sa_elastic_search
`

the role will be available in the folder `softasap.sa_elastic_search`
Please adjust the path accordingly.

```YAML

     - {
         role: "softasap.sa_elastic_search"
       }

```

Standalone box demo
-------------------

`box-example/` provisions a single box: fetch the role with
`./init_galaxy.sh`, then run
`REMOTE_HOST=<address> ./provision_box.sh` (connection parameters come
from the environment — see the script header). No java provisioning is
involved; the bundled JDK ships inside the package.

Molecule tests
--------------

Default scenario (libvirt/KVM): ubuntu2404, debian13, rocky9 — 4096MB
each (Elasticsearch is memory-hungry). Docker scenario (CI): geerlingguy
ubuntu2404 + ubuntu2604 with real systemd (safe cgroup-v2 recipe). The
verifier executes the engine end-to-end: index a document with a unique
payload over the HTTP API, search it back, restart the service and prove
the document survives.

```
make molecule-docker            # docker scenario (CI parity)
make molecule-libvirt           # libvirt matrix
```

##Checkers:

https://github.com/adrienverge/yamllint
yamllint -c yamllint.yml

ansible-lint

Migration notes (legacy → boilerplate, 2026-12-31)
--------------------------------------------------

* **Version line:** `elasticsearch_family` default bumped `7.x` (EOL) →
  `9.x` (current stable; verified live — the 9.x apt suite publishes up
  to 9.6.0, 8.x maintenance up to 8.19.27, no 10.x suite exists yet).
  The repo is family-tracked: unpinned installs always resolve to the
  newest patch of the family.
* **Repo wiring modernized:** deprecated `apt_key` + one-line
  `apt_repository` replaced by a signed-by keyring (`get_url` +
  `gpg --dearmor` to `/etc/apt/keyrings/elastic-archive-keyring.gpg`) +
  `deb822_repository` on Debian, `rpm_key` + `yum_repository` on EL.
  The elastic signing key is unchanged since 2013
  (`D27D666CD88E42B4`, no expiry) — no re-issued-key handling needed.
  `apt-transport-https` dependency dropped (https is built into
  apt >= 1.5).
* **jvm.options:** the legacy role overwrote the whole
  `/etc/elasticsearch/jvm.options` with a 7.x-era template whose CMS GC
  flags (`-XX:+UseConcMarkSweepGC`) are **rejected by the JDK bundled
  with 8.x/9.x**. The role now leaves the packaged file intact and
  manages the heap through the officially supported
  `/etc/elasticsearch/jvm.options.d/heap.options` drop-in. Heap defaults
  equalized 1g/2g → 1g/1g (Elasticsearch recommends min == max); the
  legacy min/max variables are kept. **Upgrading a box managed by the
  legacy role:** dpkg keeps your modified (legacy-templated)
  `jvm.options` — reset it to the packaged version before/after
  upgrading, or the node will not start on the bundled JDK.
* **Init system detection:** the legacy `__detect_init_system.yml` bash
  probe (upstart/systemd/sysv-init) is replaced by an
  `ansible_service_mgr == systemd` assert — the deb/rpm packages ship
  systemd units only on all supported platforms.
* **elasticsearch.yml:** the legacy role never templated it (package
  defaults). The role now manages it explicitly: cluster/node name,
  bind address, port, `discovery.type: single-node` (dev mode — no
  bootstrap checks on the lab matrix) and the security switch.
* **Bundled JDK:** the legacy `box-example` wired `sa_java_corretto`
  alongside the role; modern packages bundle their own JDK, so the
  external java dependency is dropped everywhere.
* **Alpine dropped from the matrix:** elastic.co publishes deb/rpm/tar/
  docker artifacts only — no musl/apk packages — and the bundled JDK is
  glibc-linked; there is no supported Alpine install path (verified
  against the artifacts.elastic.co suites, 2026-12-31).
* **Legacy scaffolding replaced:** `.travis.yml` + 19 `tests/Dockerfile.*`
  test images + `tests/setup*`, `initctl_faker`, `inventory` → GitHub
  Actions CI (`ci.yml`, `release.yml`) + molecule docker scenario;
  Pipfile/Pipfile.lock → shared Poetry env; VirtualBox bionic molecule
  matrix → libvirt matrix (ubuntu2404/debian13/rocky9) + docker scenario;
  molecule's testinfra verifier → ansible verifier running the GOLD
  round-trip; prudentia-era `box-example` scripts (`bootstrap.sh`,
  `bootstrap_mac.sh` python2 pip, dead `.projmodules` `init.sh`) →
  env-driven `provision_box.sh` + galaxy `init_galaxy.sh`/
  `requirements.yml` + FQCN python3 `box.yml`.
* `version.txt` untouched (release numbering is the owner's call).

Copyright and license
---------------------

Code is dual licensed under the [BSD 3 clause] (https://opensource.org/licenses/BSD-3-Clause) and the [MIT License] (http://opensource.org/licenses/MIT). Choose the one that suits you best.

Reach us:

Subscribe for roles updates at [FB] (https://www.facebook.com/SoftAsap/)

Join gitter discussion channel at [Gitter](https://gitter.im/softasap)

Discover other roles at  http://www.softasap.com/roles/registry_generated.html

visit our blog at http://www.softasap.com/blog/archive.html 
