import os

import testinfra.utils.ansible_runner

testinfra_hosts = testinfra.utils.ansible_runner.AnsibleRunner(
    os.environ['MOLECULE_INVENTORY_FILE']).get_hosts('all')


def test_hosts_file(host):
    f = host.file('/etc/hosts')

    assert f.exists
    assert f.user == 'root'
    assert f.group == 'root'


def test_elasticsearch_installed(host):
    elasticsearch = host.package('elasticsearch')

    assert elasticsearch.is_installed


def test_elasticsearch_service(host):
    elasticsearch = host.service('elasticsearch')

    assert elasticsearch.is_enabled


def test_elasticsearch_layout(host):
    assert host.file('/etc/elasticsearch/elasticsearch.yml').exists
    assert host.file('/etc/elasticsearch/jvm.options').exists
    assert host.file('/etc/elasticsearch/jvm.options.d/heap.options').exists


def test_elasticsearch_port_listening(host):
    assert host.socket('tcp://0.0.0.0:9200').is_listening
