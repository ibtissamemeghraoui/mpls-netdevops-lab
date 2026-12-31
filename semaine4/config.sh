#!/bin/bash
# OSPF + LDP sur le coeur, MP-BGP et VRF sur les PE
core() {   # routeur, router-id, interfaces
  r=$1; id=$2; shift 2
  { printf 'conf t\nrouter ospf\nospf router-id %s\nnetwork 10.0.0.0/8 area 0\nexit\n' $id
    printf 'mpls ldp\nrouter-id %s\naddress-family ipv4\ndiscovery transport-address %s\n' $id $id
    for i in "$@"; do printf 'interface %s\nexit\n' $i; done
    printf 'exit-address-family\nexit\nend\n'
  } | docker exec -i clab-semaine4-$r vtysh
}
bgp() {    # routeur, router-id, voisin
  { printf 'conf t\nrouter bgp 65000\nbgp router-id %s\nno bgp default ipv4-unicast\n' $2
    printf 'neighbor %s remote-as 65000\nneighbor %s update-source lo\n' $3 $3
    printf 'address-family ipv4 vpn\nneighbor %s activate\nexit-address-family\nexit\n' $3
    for v in A:10 B:20; do
      printf 'router bgp 65000 vrf vrf%s\naddress-family ipv4 unicast\n' ${v%:*}
      printf 'redistribute connected\nlabel vpn export auto\n'
      printf 'rd vpn export 65000:%s\nrt vpn both 65000:%s\n' ${v#*:} ${v#*:}
      printf 'export vpn\nimport vpn\nexit-address-family\nexit\n'
    done
    printf 'end\n'
  } | docker exec -i clab-semaine4-$1 vtysh
}
core pe1 10.255.0.1 eth1
core p1  10.255.0.3 eth1 eth2
core pe2 10.255.0.2 eth1
bgp pe1 10.255.0.1 10.255.0.2
bgp pe2 10.255.0.2 10.255.0.1
