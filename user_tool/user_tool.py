#!/usr/bin/env python3

import os
import sys
import subprocess
import re
import argparse

# Useful variables here
validOpts = ['-c','-a','-A','-r','-R','-D','-p','-P','-i','-I','-k','-K','-B','-l','-u']
standAlone = ['-A','-R','-p','-P','-K','-I']
argumentsNeeded = ['-c','-a','-r','-i','-D','-k','-B','-l','-u']
userOnly = ['-a','-r','-i','-D','-k','-l','-u']
groupOnly = ['-B']
regex = re.compile('^[a-zA-Z0-9][\w.-_]{1,30}')
massParams = ['dc1','dc2','test','dev','oci']

# Argument parser block
parser = argparse.ArgumentParser()
parser.add_argument('-H', '--hostname', help='Target hosts for ansible. If you want to apply action to ALL hosts - use "*" with quotes instead of hostname. Examples: dev-test01, dev-test*, "*"', type=str, dest='hostname', required=True, metavar='hostname')
# Main actions
mg = parser.add_mutually_exclusive_group(required=False)
mg.add_argument('-c', '--create' , type=str, metavar=('username', 'groupname'), help='Create user in group [groupname].', nargs='+', action='store')
mg.add_argument('-a', '--admin', type=str, metavar='username', help='Create user [username] and add them to ADMIN group (sudo or wheel - auto detected).', nargs=1, action='store')
mg.add_argument('-A', '--admins', help='Create ALL users from "./config/adminusers.yml" and add them to ADMIN group (sudo or wheel - auto detected).', action='store_true')
mg.add_argument('-r', '--radmin', type=str, metavar='username', help='Create user [username] and add them to ADMIN group (sudo or wheel - auto detected). SSH session will be under root user (password for root user will be prompted.', nargs=1, action='store')
mg.add_argument('-R', '--radmins', help='Create ALL users from "./config/adminusers.yml" and add them to ADMIN group (sudo or wheel - auto detected). SSH session will be under root user (password for root user will be prompted.', action='store_true')
mg.add_argument('-B', '--bunch', type=str, metavar='groupname', help='Create bunch users from "./config/bunchusers.yml" and add them to [groupname] group.', nargs=1, action='store')
mg.add_argument('-D', '--delete', type=str, metavar='username', help='Delete user.', nargs=1, action='store')
mg.add_argument('-k', '--key', type=str, metavar='username', help='Install/Update SSH RSA keys for specified user.', nargs=1, action='store')
mg.add_argument('-K', '--keys', help='Install/Update SSH RSA keys for ALL users.', action='store_true')
mg.add_argument('-i', '--uid', type=str, metavar='username', help='Update UID for specified user. Only if user already exist. CAUTION: This option CAN CHANGE UID of any user, like "weblogic" or "dbarch".', nargs=1, action='store')
mg.add_argument('-I', '--uids', help='Update UID for ALL users. Only for existing users. Only if UID between 1200 and 1300.', action='store_true')
mg.add_argument('-l', '--lock', type=str, metavar='username', help='Lock user.', nargs=1, action='store')
mg.add_argument('-u', '--unlock', type=str, metavar='username', help='Unlock user.', nargs=1, action='store')
# Additional actions
og=parser.add_argument_group('Additional options')
og.add_argument('-p', help='Create placeholder user. Configuration file is "./condig/placeholder.yml)".', action='store_true')
og.add_argument('-P', help='Create placeholder user under root account. Configuration file is "./condig/placeholder.yml)".', action='store_true')
args = parser.parse_args()

try:
  argcount = len(sys.argv) - 1
except Exception:
  argcount = 0

def isIP (str) -> bool:
  a = str.split('.')
  if len(a) != 4:
    return False
  for x in a:
    if not x.isdigit():
      return False
    i = int(x)
    if i<0 or i>255:
      return False
  return True

# Source command: ansible-playbook -i "$1," <some module>.yml -e "target_hosts=$1"
def spawnSAmodule(inv,hn,mod):
  ph = subprocess.run(['ansible-playbook', '-i' ,inv, mod, '-e', 'target_hosts={}'.format(hn.lower())])
  if ph.returncode != 0:
    print ("{} module run error".format(mod))
    sys.exit()

def spawnRootSAmodule(inv,hn,mod):
  ph = subprocess.run(['ansible-playbook', '-i' ,inv, mod, '-e', 'target_hosts={}'.format(hn.lower()), '--ask-pass'])
  if ph.returncode != 0:
    print ("{} module run error".format(mod))
    sys.exit()

def spawnUSRmodule(inv,hn,mod,usr):
  ph = subprocess.run(['ansible-playbook', '-i' ,inv, mod, '-e', 'target_hosts={}'.format(hn.lower()),'-e', 'target_user={}'.format(usr.lower())])
  if ph.returncode != 0:
    print ("{} module run error".format(mod))
    sys.exit()

def spawnBGRPmodule(inv,hn,mod,grp):
  ph = subprocess.run(['ansible-playbook', '-i' ,inv, mod, '-e', 'target_hosts={}'.format(hn.lower()),'-e', 'target_group={}'.format(grp.lower())])
  if ph.returncode != 0:
    print ("{} module run error".format(mod))
    sys.exit()

def spawnRootUSRmodule(inv,hn,mod,usr):
  ph = subprocess.run(['ansible-playbook', '-i' ,inv, mod, '-e', 'target_hosts={}'.format(hn.lower()),'-e', 'target_user={}'.format(usr.lower()),'--ask-pass'])
  if ph.returncode != 0:
    print ("{} module run error".format(mod))
    sys.exit()

def spawnGRPmodule(inv,hn,mod,usr,grp):
  ph = subprocess.run(['ansible-playbook', '-i' ,inv, mod, '-e', 'target_hosts={}'.format(hn.lower()),'-e', 'target_user={}'.format(usr.lower()),'-e', 'target_group={}'.format(grp.lower())])
  if ph.returncode != 0:
    print ("{} module run error".format(mod))
    sys.exit()

def validateArg (*params) -> bool:
  if len(params) == 1:
    if not regex.match(params[0]):
      print ('Username/Groupname "{}" is not valid. Username/Groupname must consist of latin letters, numbers, symbols ".","_","-" and be greater than 1 character and shorter than 30 characters.'.format(params[0]))
      sys.exit()
    else:
      return True
  elif len(params) == 2:
    if not regex.match(params[0]) and not regex.match(params[1]):
      print ('Username "{un}" and groupname "{gn}" is not valid. Username and groupname must consist of latin letters, numbers, symbols ".","_","-" and be greater than 1 character and shorter than 30 characters.'.format(un=params[0],gn=params[1]))
      sys.exit()
    elif not regex.match(params[0]) and regex.match(params[1]):
      print ('Username "{}" is not valid. Username must consist of latin letters, numbers, symbols ".","_","-" and be greater than 1 character and shorter than 30 characters.'.format(params[0]))
      sys.exit()
    elif regex.match(params[0]) and not regex.match(params[1]):
      print ('Groupname "{}" is not valid. Groupname must consist of latin letters, numbers, symbols ".","_","-" and be greater than 1 character and shorter than 30 characters.'.format(params[1]))
      sys.exit()
    else:
      return True
  else:
    return False

# Basic check arguments count
if argcount < 2 or any(item in ['-h','--help'] for item in sys.argv) or not any(item in validOpts for item in sys.argv):
  parser.print_help()
  sys.exit()

# Validate hostname
if args.hostname != '*' and not isIP(args.hostname) and not regex.match(args.hostname):
  print ('Hostname "{}" is not valid. Hostname argument must be IP address or hostname or host mask or "*" (with quotes).'.format(args.hostname))
  sys.exit()

# First arg is IP or hostname - setting up host and target variables
if isIP(args.hostname):
  invaddr = '{},'.format(args.hostname)
  hnaddr = args.hostname
elif (args.hostname == '*' or regex.match(args.hostname)) and args.hostname not in massParams:
  invaddr = '/opt/ansible/inventories/netbox_dynamic/inventory.yml'
  hnaddr = args.hostname
elif args.hostname == 'dc1':
  invaddr = '/opt/ansible/inventories/netbox_dynamic/automated_dc1.yml'
  hnaddr = 'all'
elif args.hostname == 'dc2':
  invaddr = '/opt/ansible/inventories/netbox_dynamic/automated_dc2.yml'
  hnaddr = 'all'
elif args.hostname == 'test':
  invaddr = '/opt/ansible/inventories/netbox_dynamic/automated_test.yml'
  hnaddr = 'all'
elif args.hostname == 'dev':
  invaddr = '/opt/ansible/inventories/netbox_dynamic/automated_dev.yml'
  hnaddr = 'all'
elif args.hostname == 'oci':
  invaddr = '/opt/ansible/inventories/netbox_dynamic/automated_oci.yml'
  hnaddr = 'all'
else:
  print ('Unexpected error while hostname parsing. Hostname is: {}'.format(args.hostname))
  sys.exit

# Starting modules
# In python 3.10+ added 'CASE' (switch) (T_T)
# Additional modules first
if args.p == True:
  print ('Create placeholder user at "{}"'.format(args.hostname))
  spawnSAmodule(invaddr,hnaddr,'add_placeholder.yml')
elif args.P == True:
  print ('Create placeholder user at "{}" under root account'.format(args.hostname))
  spawnSAmodule(invaddr,hnaddr,'root_add_placeholder.yml')

# Main modules
# Stanadlone modules without args
# -A --admins
if args.admins == True:
  print ('Creating ALL admins at "{}".'.format(args.hostname))
  spawnSAmodule(invaddr,hnaddr,'create_admin_users.yml')
  sys.exit()

# -R --radmins
if args.radmins == True:
  print ('Creating ALL admins at "{}" under root account.'.format(args.hostname))
  spawnRootSAmodule(invaddr,hnaddr,'root_create_admin_users.yml')
  sys.exit()

# -I --uids
if args.uids == True:
  print ('Updaing UIDs for ALL users at "{}"'.format(args.hostname))
  spawnSAmodule(invaddr,hnaddr,'id_update_all.yml')
  sys.exit()

# -K --keys
if args.keys == True:
  print ('Installing or updating SSH RSA keys for ALL users at "{}"'.format(args.hostname))
  spawnSAmodule(invaddr,hnaddr,'keys_update_all.yml')
  sys.exit()

# -c --create
if args.create != None:
  if len(args.create) == 1:
    if validateArg(args.create[0]):
      print ('Groupname is not set, using username "{}" instead.'.format(args.create[0]))
      print ('Creating user "{un}" in group "{gn}" at "{hn}".'.format(un=args.create[0],gn=args.create[0],hn=args.hostname))
      spawnGRPmodule(invaddr,hnaddr,'create_user_in_group.yml',args.create[0],args.create[0])
      sys.exit()
  elif len(args.create) == 2:
    if validateArg(args.create[0],args.create[1]):
      print ('Creating user "{un}" in group "{gn}" at "{hn}".'.format(un=args.create[0],gn=args.create[1],hn=args.hostname))
      spawnGRPmodule(invaddr,hnaddr,'create_user_in_group.yml',args.create[0],args.create[1])
      sys.exit()
  else:
    print ('Unexpected error with arguments count for "--create". Arguments are: "{}"'.format(args.create))
    sys.exit()

# -a --admin
if args.admin != None:
  if len(args.admin) == 1:
    if validateArg(args.admin[0]):
      print ('Creating admin user "{un}" at "{hn}"'.format(un=args.admin[0], hn=args.hostname))
      spawnUSRmodule(invaddr, hnaddr, 'create_admin_user.yml', args.admin[0])
      sys.exit()
  else:
    print ('Unexpected error with arguments count for "--admin". Arguments are: "{}"'.format(args.admin))
    sys.exit()

# -B --bunch
if args.bunch != None:
  if len(args.bunch) == 1:
    if validateArg(args.bunch[0]):
      print ('Creating bunch users from ./config/bunchusers.yml in group "{gn}" at "{hn}"'.format(gn=args.bunch[0], hn=args.hostname))
      spawnBGRPmodule(invaddr, hnaddr, 'create_bunch_users.yml', args.bunch[0])
      sys.exit()
  else:
    print ('Unexpected error with arguments count for "--bunch". Arguments are: "{}"'.format(args.bunch))
    sys.exit()

# -r --radmin
if args.radmin != None:
  if len(args.radmin) == 1:
    if validateArg(args.radmin[0]):
      print ('Creating admin user "{un}" at "{hn}" under root account'.format(un=args.radmin[0], hn=args.hostname))
      spawnRootUSRmodule(invaddr, hnaddr, 'root_create_admin_user.yml', args.radmin[0])
      sys.exit()
  else:
    print ('Unexpected error with arguments count for "--radmin". Arguments are: "{}"'.format(args.radmin))
    sys.exit()

# -i --uid
if args.uid != None:
  if len(args.uid) == 1:
    if validateArg(args.uid[0]):
      print ('Updating UID for user "{un}" at "{hn}".'.format(un=args.uid[0], hn=args.hostname))
      spawnUSRmodule(invaddr, hnaddr, 'id_update.yml', args.uid[0])
      sys.exit()
  else:
    print ('Unexpected error with arguments count for "--uid". Arguments are: "{}"'.format(args.uid))
    sys.exit()

# -k --key
if args.key != None:
  if len(args.key) == 1:
    if validateArg(args.key[0]):
      print ('Installing/Updating SSH RSA key for user "{un}" at "{hn}".'.format(un=args.key[0], hn=args.hostname))
      spawnUSRmodule(invaddr, hnaddr, 'keys_update.yml', args.key[0])
      sys.exit()
  else:
    print ('Unexpected error with arguments count for "--key". Arguments are: "{}"'.format(args.key))
    sys.exit()

# -D --delete
if args.delete != None:
  if len(args.delete) == 1:
    if validateArg(args.delete[0]):
      print ('Deleting user "{un}" at "{hn}".'.format(un=args.delete[0], hn=args.hostname))
      spawnUSRmodule(invaddr, hnaddr, 'delete_user.yml', args.delete[0])
      sys.exit()
  else:
    print ('Unexpected error with arguments count for "--delete". Arguments are: "{}"'.format(args.key))
    sys.exit()

# -l --lock
if args.lock != None:
  if len(args.lock) == 1:
    if validateArg(args.lock[0]):
      print ('Locking user "{un}" at "{hn}".'.format(un=args.lock[0], hn=args.hostname))
      spawnUSRmodule(invaddr, hnaddr, 'lock_user.yml', args.lock[0])
      sys.exit()
  else:
    print ('Unexpected error with arguments count for "--lock". Arguments are: "{}"'.format(args.key))
    sys.exit()

# -u --unlock
if args.unlock != None:
  if len(args.unlock) == 1:
    if validateArg(args.unlock[0]):
      print ('Unlockin user "{un}" at "{hn}".'.format(un=args.unlock[0], hn=args.hostname))
      spawnUSRmodule(invaddr, hnaddr, 'unlock_user.yml', args.unlock[0])
      sys.exit()
  else:
    print ('Unexpected error with arguments count for "--unlock". Arguments are: "{}"'.format(args.key))
    sys.exit()


print ('Only placeholder, huh?')
