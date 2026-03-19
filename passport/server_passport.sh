#!/usr/bin/env bash
# 

if [[ $1 =~ ^[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}$ ]]
  then
    echo "Host IP is $1"
    ansible-playbook -i "$1," server_passport.yml -e "target_hosts=$1"
  else
    echo "Host name is $1"
    ansible-playbook  -i "/opt/ansible/inventories/netbox_dynamic/inventory.yml" server_passport.yml -e "target_hosts=$1"
fi



