import sensor, image, time, math, lcd, os, pyb
from pyb import UART, Pin, Timer


value = './dfg.txt' # Calibration information storage location

high_z = 50   # the default height of the end of the robotic arm when picking up blocks
bx = 140    # Default coordinates for block calibration
by = 120     # Default coordinates for block calibration
cy = 0  # Coordinate offset
cx = 0  # Coordinate offset

# Set color threshold
thresholds = [(0, 100, 25, 127, -128, 127),    #Red
              (0, 100, -128, -18, 11, 127),    #Green
              (1, 100, -128, 127, -128, -20)]  #Blue

# Set up the sorting area
color_roi = (bx-75, by-75, 150, 150)
# set monitor screen sight area
lcd_roi = (bx-65, by-82, 128, 160)

# Wait for the robot arm movement to complete
def mirobot_wait_finish():
    inByte = ''
    print('wait')
    while inByte.find('>'):
        while uart.any() > 0:
            inByte = uart.readline().decode()
       #lcd.display(sensor.snapshot())
    #print(inByte)  # Print the return data of the robotic arm for debugging and development
    print('finish')

# Screen initialization
lcd.init()
print('LCD INIT')

pyb.delay(1000)  # Delay 1s

# Set the serial port
uart = UART(3, 115200)

# Set button pin
Key = Pin('P6', Pin.IN, Pin.PULL_UP)


# Set the brightness of the onboard light
tim = Timer(4, freq=1000)           # Create a timer object using timer 4-trigger at 1000Hz
Led = tim.channel(3, Timer.PWM, pin=Pin("P9"), pulse_width_percent=50)  # Configure the initial pulse width percentage of Pin9 to 50 (turn on the onboard fill light)

# Onboard signal light
Led_R = pyb.LED(1) # Red LED = 1
Led_G = pyb.LED(2) # Green LED = 2
Led_B = pyb.LED(3) # Blue LED = 3


Led_R.on()  # Red light on
keyvalue = Key.value()          # Read button state
pyb.delay(1000)

# Robotic arm initialization
uart.write("$40 = 1\n")         # Let the arm open the return message
uart.write("$H\n")              # reset the arm
mirobot_wait_finish()           # Wait for completion
pyb.delay(2000)
uart.write("M20 G90 G00 F2000\n")   # Set the coord mode of the robotic arm
uart.write("M3S0\n")                # Turn off the air pump
uart.write("X150 Y-150\n")          # Remove the robotic arm to prevent it blocking the camera
mirobot_wait_finish()               # Wait for the action to complete

# Camera initialization
sensor.reset()                           # Initialize the camera
sensor.set_pixformat(sensor.RGB565)      # Set the image color format to RGB565 color graph
sensor.set_framesize(sensor.QVGA)        # Set the image size to QVGA (320x240)
sensor.skip_frames(time = 2000)          # Wait for the setting to take effect
sensor.set_auto_gain(False)              # If color recognition is used, it must be turned off
sensor.set_auto_whitebal(False)          # If color recognition is used, it must be turned off

Led_R.off()  # Red light off

# If the button is pressed when power on, the coord mode
if keyvalue==0:
    Led_B.on()                           # Blue light on
    # Calibrate the image position and wait until the button is pressed
    while Key.value():
        img = sensor.snapshot()
        img.draw_cross(bx, by, color = (0, 0, 0), size = 10, thickness = 1)       # Draw a cross
        img.draw_rectangle(bx-50, by-50, 100,100, color = (0, 0, 0), thickness = 1, fill = False)       # Draw a box with a side length of 100
        lcd.display(img,roi = lcd_roi)
    uart.write('X210Y0'+'z'+str(high_z)+'\n')       # The end of the robotic arm moves to X210 Y0 Z50, where it is directly above the center of the calibration board

    keytime = 0                          # Place the red disc in the center of the calibration plate
    # Calibrate the height of the suction cup, and wait for the button to be long pressed
    while(True):
        img = sensor.snapshot()
        lcd.display(img,roi = lcd_roi)
        while Key.value()==0:
            keytime+=1
            pyb.delay(1)
        if keytime in range(20,500):     # Short press the button, the end of the robot arm will move down 1mm
            high_z-=1
            uart.write('z'+str(high_z)+'\n') # Print height
            if high_z < -10:
                print('error\n')
                break
        elif keytime > 2000:             # Long press to confirm the height and exit calibration
            uart.write("X150Y-150Z120\n")# Remove the robotic arm to prevent blocking the camera
            print("X150Y-150Z120")
            mirobot_wait_finish()        # Wait for the action to complete
            # Automatic calibration
            while(True):
                find = 0
                img = sensor.snapshot()
                for blob in img.find_blobs(thresholds, x_stride=5, y_stride=5,pixels_threshold=50):     #Identify the red block
                    if blob.code() == 1: # After the red block is recognized, set the center coordinates of the recognized block as the default coordinates for calibration
                        img.draw_string(blob.x(), blob.y() + 10, 'R')
                        img.draw_cross(blob.cx(), blob.cy())
                        img.draw_rectangle(blob.rect())
                        bx=blob.cx()
                        by=blob.cy()
                        print('colour：',blob.cx(), blob.cy())
                        find = 1
                        break
                if find == 1:
                    break
                lcd.display(img,roi = lcd_roi) # lcd
            pyb.delay(1000)
            # Record calibration information
            f = open(value,'w')
            f.write(str(high_z)+'\n')
            f.write(str(bx)+'\n')
            f.write(str(by)+'\n')
            print('Variable writing...')
            print('Initial height：',high_z)
            print('x Relative coordinates：',bx)
            print('y Relative coordinates：',by)
            f.close()
            break
        keytime = 0
    Led_B.off()  # Blue light off

# Read calibration information
try:
    f = open(value,'r')
    high_z = int(f.readline())
    bx = int(f.readline())
    by = int(f.readline())
    print('Variable writing...')
    print('Initial height：',high_z)
    print('x Relative coordinates：',bx)
    print('y Relative coordinates：',by)
# Otherwise write default parameters
except:
    f = open(value,'w')
    f.write(str(high_z)+'\n')
    f.write(str(bx)+'\n')
    f.write(str(by)+'\n')
    print('Variable writing...')
    print('Initial height：',high_z)
    print('x Relative coordinates：',bx)
    print('y Relative coordinates：',by)
    f.close()
else:
    f.close()

Led_G.on()  # Green light on
# Sorting blocks
while(True):
    img = sensor.snapshot()                 # Get image
    img.draw_cross(bx, by, color = (0, 0, 0), size = 10, thickness = 1)
    img.draw_rectangle(bx-50, by-50, 100,100, color = (0, 0, 0), thickness = 1, fill = False)
    # Find the color block in the color_roi range
    for blob in img.find_blobs(thresholds, roi = color_roi, x_stride=15, y_stride=15,pixels_threshold=150):
        color = ''
        print(str(blob.code()))             # Print threshold code
        if blob.code() == 1:
            color = 'R'
            img.draw_string(blob.x(), blob.y() + 10, 'R')
        elif blob.code() == 2:
            color = 'G'
            img.draw_string(blob.x(), blob.y() + 10, 'G')
        elif blob.code() == 4:
            color = 'B'
            img.draw_string(blob.x(), blob.y() + 10, 'B')

        img.draw_cross(blob.cx(), blob.cy()) # Draw cross
        img.draw_rectangle(blob.rect())      # Draw a box
        lcd.display(img,roi = lcd_roi)       # lcd display
        print('Center coordinates：',bx, by)
        print('Color coordinates：',blob.cx(), blob.cy())

        # Color coordinate conversion (the upper left corner of the image is the origin of the coordinate)
        y = 0+(blob.cy()-by+cy)
        x = 210+(bx-blob.cx()+cx)
        print('Relative coordinates：',x, y)

        # Send instructions to the robotic arm
        output_str="x%d y%d \n" % (x, y)
        print('Output coordinates：'+output_str)
        uart.write(output_str)                # Move the suction cup directly above the color blocks
        mirobot_wait_finish()                 # Wait for the movement to complete
        uart.write('Z'+str(high_z)+'\n')      # Decrease the height of the suction cup
        uart.write(" M3 S1000"+'\n')          # Turn on the air pump
        mirobot_wait_finish()                 # Wait for the movement to complete
        uart.write("Z120\n")                  # Increase the height of the suction cup
        mirobot_wait_finish()                 # Wait for the movement to complete
        if color == 'R':                      # Move the suction cup to the storage area
            uart.write("X70Y-150\n")
        elif color == 'B':
            uart.write("X210Y-150\n")
        elif color == 'G':
            uart.write("X140Y-150\n")
        mirobot_wait_finish()                 # Wait for the movement to complete
        uart.write("M3S0\n")                  # Turn off the air pump
        break
def populate():
            xpositions = list()
            ypositions = list()
            img = sensor.snapshot()
            blobs = img.find_blobs(thresholds, roi = color_roi, x_stride=2, y_stride=2,pixels_threshold=150)
            if len(blobs) != 0:
                nnpx = blobs[0].cx()
                nnpy = blobs[0].cy()
                blob1 = []
                for i in range(10):
                    distance = 20
                    nearest_blob = None
                    img = sensor.snapshot()
                    for blob in img.find_blobs(thresholds, roi = color_roi, x_stride=2, y_stride=2,pixels_threshold=150):
                        current_distance = math.sqrt((blob.cx()-nnpx)**2 + (blob.cy() - nnpy)**2)
                        if current_distance < distance:
                            distance = current_distance
                            nearest_blob = blob
                    blob1.append(nearest_blob)
                    nnpx = nearest_blob.cx()
                    nnpy = nearest_blob.cy()
                for blob in blob1:
                    xpositions.append(blob.cx())
                    ypositions.append(blob.cy())
                meanX = sum(xpositions) / len(xpositions)
                meanY = sum(ypositions) / len(ypositions)
                varianceX = sum((x - meanX)**2 for x in xpositions) / (len(xpositions) - 1)
                varianceY = sum((y - meanY)**2 for y in ypositions) / (len(ypositions) - 1)
                stdX = math.sqrt(varianceX)
                stdY = math.sqrt(varianceY)
