#!/bin/bash
# Active LDP sur les trois routeurs (à lancer après le déploiement)
ldp() {
  r=$1; id=$2; shift 2
  args=(-c "conf t" -c "mpls ldp" -c "router-id $id" -c "address-family ipv4" -c "discovery transport-address $id")
  for i in "$@"; do args+=(-c "interface $i" -c "exit"); done
  sudo docker exec clab-semaine3-$r vtysh "${args[@]}"
}
ldp pe1 10.255.0.1 eth1
ldp p1 10.255.0.3 eth1 eth2
ldp pe2 10.255.0.2 eth1
