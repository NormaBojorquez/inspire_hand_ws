# from inspire_dds import inspire_hand_touch, inspire_hand_ctrl, inspire_hand_state
import sys
from inspire_sdkpy import inspire_sdk, inspire_hand_defaut
import time

#from ControlExt import FORCE_VALUE

class HeadlesDriver:
    def __init__(self):
        self.stops = False
        self.force_value = 0

    def stop(self):
        self.stops = True

    def set_force(self, value):
        self.force_value = value

    def initialize():
        handler = inspire_sdk.ModbusDataHandler(ip="192.168.123.211", LR="r", device_id=0)
        time.sleep(0.5)

        call_count = 0
        start_time = time.perf_counter()

        try:
            while True:
                data_dict = handler.read()  # Read data from the hand
                
                print("data_dict", data_dict)  # Print the retrieved data
                call_count += 1
                time.sleep(0.001)  # Pause 1 ms
                
                ang = data_dict["states"]["ANGLE_ACT"]
                pos = data_dict["states"]["POS_ACT"]
                force = data_dict["states"]["FORCE_ACT"]
                current = data_dict["states"]["CURRENT"]
                status = data_dict["states"]["STATUS"]
                            
                print("ANGLE: ", ang, " POSITION ", pos, " FORCE: ", force, " CURRENT: ", current, " STATUS: ", status)
                
                #if force >= self.force_value:
                #   print("OVER FORCE")

                # Print frequency every 10 calls

                if call_count % 10 == 0:
                    elapsed_time = time.perf_counter() - start_time
                    frequency = call_count / elapsed_time
                    print(
                        f"Current frequency: {frequency:.2f} Hz, "
                        f"Call count: {call_count}, "
                        f"Elapsed time: {elapsed_time:.6f} seconds"
                    )

        except KeyboardInterrupt:
            elapsed_time = time.perf_counter() - start_time
            frequency = call_count / elapsed_time if elapsed_time > 0 else 0
            print(
                f"Program terminated. "
                f"Total calls: {call_count}, "
                f"Total time: {elapsed_time:.6f} seconds, "
                f"Final frequency: {frequency:.2f} Hz"
            )

if __name__ == "__main__":
    HeadlesDriver.initialize()
