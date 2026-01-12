import subprocess
import os
from net_utils import get_logger
import time
import traceback
from pathlib import Path



WIFI_ACCESSPOINT_SCRIPT_FILE = f'{Path(__file__).parent}/wifi_options/wifi-connect'
ckpt_file = '/tmp/network.ckpt'

# get device mac address based experiment name
eth0_mac_cmd = "ifconfig wlan0 | grep ether | awk 'END { print $2;}'"
mac_address = subprocess.check_output(eth0_mac_cmd, shell=True).decode('utf-8')
rpi_hostname = f"{mac_address.replace(':', '')}".replace('\n', '').replace('$', '')
print(f"Hostname: {rpi_hostname}")

# Get wifi accesspoint Details
ACCESS_POINT_GATEWAY = '192.168.42.5'
ACCESS_POINT_PORT = '80'
ACCESS_POINT_SSID = f'RPI-Zero ({rpi_hostname})'
ACCESS_POINT_UI_DIR = f'{Path(__file__).parent}/wifi_options/ui'

class bcolors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'

def execute_cmd(msg, cmd, logger, show_command=True):
	logger.info(msg)
	if show_command:
		print("Executing: " + bcolors.OKBLUE + f"{' '.join(cmd)}" + bcolors.ENDC)
	ps = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
	stdout, stderr = ps.communicate()
	ps.wait()
	print("Output: " + bcolors.OKGREEN + stdout.decode() + bcolors.ENDC)
	if len(stderr.decode().strip()) > 0:
		print("Error: " + bcolors.FAIL + stderr.decode() + bcolors.ENDC)
	return stdout.decode(), stderr.decode()

if __name__ == '__main__':
	logger = get_logger("wifi_connect", logdir = f'/home/pi/cache/logs', console_log=False)

	# over the loop check if network access point exists, and is active, if not, initialize accesspoint script
	while True:
	#check current access point
		ps = subprocess.Popen(['iwgetid'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
		try:
			output = subprocess.check_output(('grep', 'ESSID'), stdin=ps.stdout).decode()
			network_name = output.replace("\n","").split("ESSID:")[-1]
			with open(ckpt_file,'w') as ckpt_f:
				ckpt_f.write(f'connected|{network_name}')
			logger.info(f"got access point {str(output)}:{network_name}")
		except subprocess.CalledProcessError:
			# grep did not match any lines
			logger.info("No wireless networks connected, need to initialize accesspoint...")
			with open(ckpt_file,'w') as ckpt_f:
				ckpt_f.write(f'not_connected|{ACCESS_POINT_SSID}|{ACCESS_POINT_GATEWAY}|{ACCESS_POINT_PORT}')
			proc_out = subprocess.run([WIFI_ACCESSPOINT_SCRIPT_FILE,
			'-g', ACCESS_POINT_GATEWAY,
			'-o', ACCESS_POINT_PORT,
			'-s',ACCESS_POINT_SSID,
			'-u',ACCESS_POINT_UI_DIR],capture_output=True, text=True)
			logger.info(f"Connected to access point with logs {str(proc_out.stdout)}")
		
		time.sleep(10)
		
