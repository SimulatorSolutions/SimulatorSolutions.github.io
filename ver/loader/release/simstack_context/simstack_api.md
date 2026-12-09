# SimStack Library API Reference

Auto-generated from Arduino library headers. Each section's `## ClassName` heading
is a stable anchor that the Loader's ContextLibrary parses to inject only the
classes referenced by the active sketch.

**Do not hand-edit this file.** Regenerate via the TokenMaker Generator app.

## ARINC740Printer
*From: ARINC740Printer.h*

ARINC 740 cockpit printer protocol handler for SimStack ARINC board

### Public Variables

- `byte cmdbyte`

---

## ARINCBus
*From: ARINCBus.h*

Interface to the Holt 3585 ARINC 429 chip on the SimStack ARINC addon board.

### Methods

- `void setupBus(uint16_t _controlreg=0)`
- `bool RxAvailable()`
- `bool TxAvailable()`
- `bool filterLabel(int label, bool set)`
- `void sendData(long data)`
- `unsigned long getData()`
- `uint8_t getStatusRegister()`
- `uint16_t getControlWord()`
- `void sendEquipID(char equipID[3])`

### Example sketch: XDR_Transponder_WXR.ino

```cpp
#include <Arduino.h>
#include <config.h>
//==========================================================================================================

// SimStack / Panel Info
// --------------------------
SIMSTACK_CODE(XDR); // 3 Numbers / Characters ONLY!                   		// Unique on Network.  ** Used for MAC address ** can be letters / numbers
SIMSTACK_DESCRIPTION(Transponder and Analog WXR);                    	     // Panel Description displayed in Router - AS SHORT AS POSSIBLE

SIMSTACK_IP(192,168,25,124);                                             	// IP address of this SimStack
SERVER_IP(192,168,25,60);                                               	// IP of PSX Server
SERVER_PORT(10748);                                                     	// Port of PSX Server

SIMSTACK_ADDON_INPUT_BOARDS(0);                                         	// Number of INPUT addon boards - 1 to 4.  Do not include Foundation Board!
SIMSTACK_ADDON_OUTPUT_BOARDS(0);                                        	// Number of OUTPUT addon boards - 1 to 7.  Do not include Foundation Board!

// System Switches - Comment out to disable (OFF).
// ----------------------------

#define NOTIFY_VARS												// Default: ON. Send 'notify=' string to server
#define SWITCHES                                       	               	// Include Switch code - Either Switches or CBs, not both!
#define LIGHTS                                         	               	// Include Lights code
#define ANALOG														// Include Analog code

 /********************************************************************************************************
 *  CORE SYSTEM INCLUDES - DO NOT EDIT!                                                                  *
 *********************************************************************************************************
 *                                                                                                       *
 *  This must come AFTER the definitions above as they are referenced in the below                       *                                                                             *
 *  These are CRITICAL and must be included in all instances of code.                                    *
 *                                                                                                       */
 #include <SPI.h>                   // Required for many hardware interfaces                             *
 #include <Ethernet.h>              //                                                                   *
 #include <EthernetClient.h>        //                                                                   *
 #include <EEPROM.h>                 //                                                                   *
 #include <utility/w5100.h>         // Improve timeout on the ethernet //CHEWS UP 50 BYTES!!!!!          *
 #include <PSXCommon.h>             // Common functions for almost all PSX Code.                         *
 #include <PSXPower.h>              // Master Dim and Test                                               *
 #include <PSXMCP23S17.h>           //                                                                   *
 #include <PSXAnalog.h>
 #include <PSXSwitch.h>             //                                                                   *
 #include <PSXInput.h>              //                                                                   *
 #include <PSXOutput.h>             //                                                                   *
 #include <Tlc5940.h>               //                                                                   *
 /*******************************************************************************************************/

 #include <ARINCBits.h>
 #include <ARINCBus.h>
 #include <ARINCWord.h>
 #include <ARINCXpdr.h>

QS_VAR_ARRAY {&MdtVoltages,&LtVoltages,&TcasPanStat};
QI_VAR_ARRAY {&PowerBits};
QH_VAR_ARRAY {};

//==========================================================================================================
// INPUTS AND OUTPUTS
//==========================================================================================================

//  INPUTS - Digital - Switches, Encoders etc
// ---------------------------------------------------------------------------------------------------------

PSSwitch Inputs[]= {                         	// Array to hold all inputs - index in array is input pin
	PSSwitch(GENERAL_IN,&TCAS_Stdby),        	// Foundation Board, Input 1 (0) - XPDR Standby A
	PSSwitch(GENERAL_IN,&TCAS_Stdby),        	// Foundation Board, Input 2 (1) - XPDR Standby B
	PSXSwitch(GENERAL_IN,&TCAS_Stdby),        	// Foundation Board, Input 3 (2) - WXR - Side L/R
	PSXSwitch(GENERAL_IN,&TCAS_Stdby),        	// Foundation Board, Input 4 (3) - WXR - TEST
	PSXSwitch(GENERAL_IN,&TCAS_Stdby),        	// Foundation Board, Input 5 (4) - WXR - WX
	PSXSwitch(GENERAL_IN,&TCAS_Stdby),        	// Foundation Board, Input 6 (5) - WXR - WX/TURB
	PSXSwitch(GENERAL_IN,&TCAS_Stdby),        	// Foundation Board, Input 7 (6) - WXR - MAP
	PSXSwitch(GENERAL_IN,&TCAS_Stdby)        	// Foundation Board, Input 8 (7) - WXR - GAIN AUTO
};

//WXR analogs
//	PSXAnalog tiltIn(OTHER_ANALOG,1);				// WXR - Tilt
//	PSXAnalog gainIn(OTHER_ANALOG,7);                 // WXR - Gain

//  OUTPUTS - Lights etc
// ---------------------------------------------------------------------------------------------------------

SET_OUTPUT_DEFAULTS();

PSXOutput Outputs[] = {                         	// Create array of outputs - index=pin
	PSXOutput(BACKLIGHT,gDivAislePnlT144),      	// Panel Backlight - Wx Radar
	PSXOutput(BACKLIGHT,gDivAislePnlT951),      	// Panel Backlight - Transponder

	PSXOutput(GENERAL_OUT,gR7737d),            	// XPDR - Power Control Relay 5v (115V relay - plug A -  XPDR L)
	PSXOutput(GENERAL_OUT,gR7737d),            	// XPDR - Power Control Relay 5v (115V relay - plug B -  XPDR R)

	PSXOutput(GENERAL_OUT,dimRelayK2b),         	// XPDR - 28V light supply (only fail light!)
	PSXOutput(GENERAL_OUT,gR7737d),             	// XPDR - MDT Ground

	PSXOutput(GENERAL_OUT,dimRelayK2b),          	// XPDR - Fail Light ground (Not required?)
	PSXOutput(GENERAL_OUT,dimRelayK2b)           	// XPDR - Fail Light ground (Not required?)
};

//  ARINC XPDR
// ---------------------------------------------------------------------------------------------------------

ARINCBus xpdrBusA=ARINCBus(0,LOWSPEED);			// XPDR - Bus A  - Left
ARINCBus xpdrBusB=ARINCBus(1,LOWSPEED);			// XPDR - Bus B - Right
ARINCXpdr myXpdr=ARINCXpdr(3);					// XPDR - type -3 - MATT
bool isfail=false;

// WXR data
// ---------------------------------------------------------------------------------------------------------

byte sysSel=0;
int oldMode=0;
int gain[]={0,0};
int tilt[]={0,0};

char* wxButOutL="FWTMG";
char* wxButOutR="FWTmG";
char* wxButOutC="ARE";

//bool isfail=false;							// flag to track whether fail light is lit
bool anachangeflag=false;     					// shows gain or tilt has changed

//==========================================================================================================
//  SETUP - Runs once - intialises all items
//==========================================================================================================
void setup() {
	SETUP_INIT();                                                             		// Essential - stop watchdog, begin SPI
	SETUP_NOTIFY();
	//SETUP_ANALOG_INPUTS();
	//analog_AntiJitter=10;
	SETUP_SWITCH_INPUTS();                                                    		// Setup Digital Switches and Arrays
	SETUP_DIGITAL_OUTPUTS();                                                  		// Setup Digital Outputs and Arrays
	SETUP_ARINC_BUS(xpdrBusA);
	SETUP_ARINC_BUS(xpdrBusB);
	SETUP_NETWORKING();                                                       		// Start PSX Ethernet client
	SETUP_WATCHDOG();                                                         		// Enable watchdog timer to catch 'Hang'
}

//==========================================================================================================
//  MAIN LOOP - Loops continuously
//==========================================================================================================
void loop(){
	if (dataAvailable){                                                      		// Flag - We have  Ethernet data - lets process!

		CHECK_SYSTEM_COMMANDS {                                               		// Check for system commands and process (e.g. load1,2,3, id etc)
			UPDATE_SYSTEM();                                                      // Action any commands
          	if(loadComplete==true){
               	checkXpdrSide();                                            		// Ensure xpdr is set to correct side to process data
			}
              CHECK_SIT_LOAD();

		}

		CHECK_QS {    		                                           			// if a Qs received, process
			CHECK_LIGHT_VOLTAGES {UPDATE_LIGHTS();}
			CHECK_DIMTEST_VOLTAGES {
				UPDATE_DIMTEST();

			 	if(isfail==true){		 						 			// if fail circuit is active
			     	unsigned long otp=((mDT.getvoltage(dimRelayK2b))*4095L)/999L;
			     	Tlc.set(4,otp); 										// Master 28V power for lamps
			     	updateLightFlag=true;
			 	}
			}

			if(qIndex==TcasPanStat){

		     	// Transponder power
		   		if(qChars[9]=='B'){	   										// B is blank => no power, so depower
		     		Tlc.set(4,0);											// Master 28V power for lamps
		     	}

		     	if(qChars[8]=='L'){	// indicates MDT - flip MDT circuit
		     		isfail=true;
		     		unsigned long otp=((mDT.getvoltage(dimRelayK2b))*4095L)/999L;
		     		Tlc.set(4,otp); 										// Master 28V power for lamps
		     		Tlc.set(5,4095);										// MDT on

		     	} else {
		     		isfail=false;
		     		Tlc.set(5,0);		     								// MDT off
		     		Tlc.set(4,0);											// Master 28V power for lamps
		     	}
		     	updateLightFlag=true;

		    	}
		}

		CHECK_QI {                                                             	// if a Qi received, process
			// Examine Power bits for transponder
			if(qIndex==PowerBits){
				if(((atol(qChars)>>17)&0x01)==1){								// If left bit set, set PWM on,
					MANUAL_SET_OUTPUT(2,4095);
				 	myXpdr.powered[0]=true;									// set flag in library for side switching tracking
				} else {
				 	MANUAL_SET_OUTPUT(2,0);
					myXpdr.powered[0]=false;
				}
				if(((atol(qChars)>>18)&0x01)==1){
					MANUAL_SET_OUTPUT(3,4095);
					myXpdr.powered[1]=true;
				} else {
				 	MANUAL_SET_OUTPUT(3,0);
				 	myXpdr.powered[1]=false;
				}
			}
		}

		CHECK_QH {                                                              	// if a Qh received, process
		}

		CHECK_ADDON_COMMANDS();                                                  	// Process any "addon=" commands - do after Q codes for speed.
		CLEANUP_NETWORK_DATA();                                                  	// Resets Ethernet, cleaning up any recieved data
	}

	CHECK_ARINC_XPDR_BUS(xpdrBusA,myXpdr,0);                                   		// Check and update  XPDR Left bus
	CHECK_ARINC_XPDR_BUS(xpdrBusB,myXpdr,1);                                   		// Check and update  XPDR Right bus

	CHECK_DIGITAL_INPUTS();

	/**
	 * Manual inputs are used for several things;
	 *
	 * - WXR buttons
	 * - XPDR standby detection for each 'side'
	 *
	 */
	if(generalInputFlag==true){
		int myState=MANUAL_GET_INPUT();
		int myPin=INTERRUPT_PIN();
		if(myPin==0 || myPin==1){                                      			// XPDR - Pins 5 and 6 are stby for A abd B sides
               byte outpin=myPin;
               // only update if the XPDR is active.
               if(myXpdr.powered[outpin]==true){
               	myXpdr.updateStby((myPin),myState);							// XPDR - update which sides are active and which mode
  			}
          	checkXpdrSide();												// after pin changes, check xpdr side
		}/* else if(myPin==2){
			sysSel=myState;												// WXR - set the active side
			client.println("Hello World");
		}*/
		if(myPin>1){													// WXR - its a mode change of the current side
			updateWxModes(myPin,myState);									// WXR - update the mode
//			client.print("MyPin:");
//			client.print(myPin);
//			client.print(" State:");
//			client.println(myState);
		}
		generalInputFlag=false;
	}

	// WXR - Check tilt
/*	uint16_t acheck=ANALOG_CHANGED(tiltIn);
    	if(acheck!=9999){
     	long val=(acheck-517L)*4713L;
     	val=val/(1010L-517L);
     	val=4713-val;
     	if(tilt[sysSel]!=val){
     		tilt[sysSel]=val;
     		sendWxKnobs();
     	}
     }
*/

     // WXR - Check gain
     /*acheck=ANALOG_CHANGED(gainIn);
    	if(acheck!=9999){
    		bool upflag=false;												// update required flag
    		int val=acheck;
    		if(val>1010){													// Is the GAIN knob in the Auto zone
    			wxButOutC[0]='a';											// Set WXR TILT to AUTO
			if(gain[sysSel]!=0){										// if we haven't set the auto flag
				gain[sysSel]=0;										// Set GAIN to 0
				upflag=true;
			}
    		} else {
    			wxButOutC[0]='A';											// Set WXT Tilt to Manual
     		int val=(acheck*12/1010);
     		val=6-val;
	     	if(gain[sysSel]!=val){
	     		gain[sysSel]=val;
	     		upflag=true;
	     	}
     	}
     	if(upflag){
     			sendWxKnobs();										// Call Knob set Routine
     			sendWxModes();										// Call Wx Mode Routine
     	}
    	}*/

	UPDATE_DIGITAL_OUTPUTS();                                                	// if outputs (Lights etc) require updating, sends update
	CHECK_FOR_NETWORK_DATA();      		   	                     			// GET NEXT ETHERNET STREAM
	RESET_WATCHDOG();                                                        	// Pat the WatchDog
}

/**
* Read the current Pin state and update the active side as required.
* Without this, we don't come up on situation load or respond to power busses correcty
*
*/
void checkXpdrSide(){
	uint16_t indat=Chip[0].port();
	myXpdr.updateStby(0,(indat>>0)&0x01);
	myXpdr.updateStby(1,(indat>>1)&0x01);
}
/**
 * WXR button states
 *
 * Sends Qs104 which contains the current button states for Radar L and R
 *
 */

/**
 * WXR button states
 *
 * Sends Qs104 which contains the current button states for Radar L and R
 *
 */

void updateWxModes(byte intpin, byte state){
	uint16_t InputState=Chip[0].port();						// Gets the state of ALL inputs on this chip

	if(((InputState >> 7) & 1)==1){
		wxButOutC[0]='a';
	} else {
		wxButOutC[0]='A';
	}

	// Set the active side - only processed when selector is moved!
	if(((InputState >> 2) & 1)==1){
		sysSel=1;
	} else {
		sysSel=0;
		client.println("sysEel=0");
	}
	if(sysSel==1){wxButOutC[1]='r';} else {wxButOutC[1]='R';} 						// select L / R

	if(sysSel==0){
		// update the pins on the selected side
		if(((InputState >> 6) & 1)==1){wxButOutL[3]='m';} else {wxButOutL[3]='M';}		// Map
		if(((InputState >> 5) & 1)==1){wxButOutL[2]='t';} else {wxButOutL[2]='T';}		// Wx + Turb
		if(((InputState >> 4) & 1)==1){wxButOutL[1]='w';} else {wxButOutL[1]='W';}		// Wx
		if(((InputState >> 3) & 1)==1){wxButOutC[2]='e';} else {wxButOutC[2]='E';}
	} else {
		if(((InputState >> 6) & 1)==1){wxButOutR[3]='m';} else {wxButOutR[3]='M';}		// Map
		if(((InputState >> 5) & 1)==1){wxButOutR[2]='t';} else {wxButOutR[2]='T';}		// Wx + Turb
		if(((InputState >> 4) & 1)==1){wxButOutR[1]='w';} else {wxButOutR[1]='W';}		// Wx
		if(((InputState >> 3) & 1)==1){wxButOutC[2]='e';} else {wxButOutC[2]='E';}
	}
	sendWxModes();
}

/**
 *
 *  WXR - Send current Wx modes
 *
 */
void sendWxModes(){
	client.print(F("Qs104="));
	client.print(wxButOutL);
	client.print(wxButOutC);
	client.println(wxButOutR);
}

/**
 * WXR - Sends tilt and gain values for the Wx radar. bot L and R
 *
 */
void sendWxKnobs(){
	char outbuff[30];
	sprintf(outbuff,"Qs105=%d;%d;%d;%d",tilt[0],gain[0],tilt[1],gain[1]);
	client.println(outbuff);
}
```

---

## ARINCClock
*From: ARINCClock.h*

ARINC 429 clock and time data word handler for OEM cockpit clocks.

### Methods

- `void updateTime()` — Parses the current PSX time string and updates ARINC words if seconds changed. Reads the global qChars buffer (milliseconds since Unix epoch), converts to UTC hours/minutes/seconds and calendar date, then calls updateWords() if the seconds value has advanced.
- `long getTime()` — Returns the encoded ARINC 429 time word (label 150, BNR).
  - Returns: The raw 32-bit ARINC word containing packed hours/minutes/seconds.
- `long getDate()` — Returns the encoded ARINC 429 date word (label 260, BNR).
  - Returns: The raw 32-bit ARINC word containing BCD-encoded day/month/year.

### Public Variables

- `uint32_t seconds` — Current UTC seconds component (0-59).
- `uint32_t minutes` — Current UTC minutes component (0-59).
- `uint32_t hours` — Current UTC hours component (0-23).
- `uint32_t days` — Current day-of-month (1-based).
- `uint32_t year` — Current Gregorian year.
- `uint32_t month` — Current month (1-based).

---

## ARINCECP
*From: ARINCECP.h*

ARINC 429 Engine Control Panel (ECP/EFIS) protocol handler for 747-400

### Methods

- `void checkAndUpdate(unsigned long rxword)` — Decodes an incoming ARINC 429 word and sends any changes to PSX.
  - `rxword`: Raw 32-bit ARINC word received from the bus.
- `void storePsxData()` — Parses the PSX Qs448/Qs449 string and caches it internally. Call this when the PSX data for this ECP is received to update the internal psxArrayIn struct before calling sendPsxData().
- `void sendPsxData()` — Sends the cached ECP state (baro, radalt, pressure, switches) to PSX. Only transmits when blockingFlag is clear. Uses Qs448 (Captain) or Qs449 (First Officer).
- `bool powered()` — Returns the power state of the EFIS panel.
  - Returns: true if the panel is powered (butpos[13] == 'c'), false otherwise.

### Public Variables

- `int PSXRadAlt` — Cached PSX radio altitude minimums value.
- `int PSXBaroAlt` — Cached PSX barometric altitude minimums value.
- `int PSXBaro` — Cached PSX barometric pressure value.

### Example sketch: EFS_EFIS_Controller.ino

```cpp
#include <Arduino.h>
#include <config.h>
//==========================================================================================================

// SimStack / Panel Info
// --------------------------
SIMSTACK_CODE(EFS); // 3 Numbers / Characters ONLY!                   // Unique on Network.  ** Used for MAC address ** can be letters / numbers
SIMSTACK_DESCRIPTION(EFIS Controllers);                    	      	// Panel Description displayed in Router - AS SHORT AS POSSIBLE

SIMSTACK_IP(192,168,25,115);                                          // IP address of this SimStack
SERVER_IP(192,168,25,60);                                             // IP of PSX Server
SERVER_PORT(10748);                                                   // Port of PSX Server

SIMSTACK_ADDON_INPUT_BOARDS(0);                                       // Number of INPUT addon boards - 1 to 4.  Do not include Foundation Board!
SIMSTACK_ADDON_OUTPUT_BOARDS(0);                                      // Number of OUTPUT addon boards - 1 to 7.  Do not include Foundation Board!

// System Switches - Comment out to disable (OFF).
// ----------------------------
#define NOTIFY_VARS											// Default: ON. Send 'notify=' string to server
#define SWITCHES                                       	          // Include Switch code - Either Switches or CBs, not both!
#define LIGHTS                                         	          // Include Lights code

 /********************************************************************************************************
 *  CORE SYSTEM INCLUDES - DO NOT EDIT!                                                                  *
 *********************************************************************************************************
 *                                                                                                       *
 *  This must come AFTER the definitions above as they are referenced in the below                       *
 *  These are CRITICAL and must be included in all instances of code.                                    *
 *                                                                                                       */
 #include <SPI.h>                   // Required for many hardware interfaces                             *
 #include <Ethernet.h>              //                                                                   *
 #include <EthernetClient.h>        //                                                                   *
 #include <EEPROM.h>                //                                                                   *
 #include <utility/w5100.h>         // Improve timeout on the ethernet //CHEWS UP 50 BYTES!!!!!          *
 #include <PSXCommon.h>             // Common functions for almost all PSX Code.                         *
 #include <PSXPower.h>              // Master Dim and Test                                               *
 #include <PSXMCP23S17.h>           //                                                                   *
 #include <PSXSwitch.h>             //                                                                   *
 #include <PSXInput.h>              //                                                                   *
 #include <PSXOutput.h>             //                                                                   *
 #include <Tlc5940.h>               //                                                                   *
 /*******************************************************************************************************/

#include <ARINCBits.h>
#include <ARINCBus.h>
#include <ARINCWord.h>
#include <ARINCECP.h>

QS_VAR_ARRAY {&MdtVoltages,&LtVoltages,&EfisActL,&EfisActR};
QI_VAR_ARRAY {};
QH_VAR_ARRAY {};

//==========================================================================================================
// INPUTS AND OUTPUTS
//==========================================================================================================

//  INPUTS - Digital - Switches, Encoders etc
// ---------------------------------------------------------------------------------------------------------

PSXSwitch Inputs[]= {                         						// Array to hold all inputs - index in array is input pin
    PSXSwitch(SIMPLE,&EicasRcl,ON,1),
    PSXSwitch(SIMPLE,&EicasCanc,ON,1),
    PSXSwitch(SIMPLE,&EicasElec,ON,1),
    PSXSwitch(SIMPLE,&EicasGear,ON,1),
    PSXSwitch(SIMPLE,&EicasDrs,ON,1),
    PSXSwitch(SIMPLE,&EicasHyd,ON,1),
    PSXSwitch(SIMPLE,&EicasEcs,ON,1),
    PSXSwitch(SIMPLE,&EicasFuel,ON,1),
    PSXSwitch(SIMPLE,&EicasStat,ON,1),
    PSXSwitch(SIMPLE,&EicasEng,ON,1)
};

//  OUTPUTS - Lights etc
// ---------------------------------------------------------------------------------------------------------

SET_OUTPUT_DEFAULTS();

PSXOutput Outputs[] = {                                                   	// Create array of outputs - index=pin
    PSXOutput(BACKLIGHT,gT137),                                            // Backlight - Left
    PSXOutput(GENERAL_OUT,dimRelayK2a),                                    // 5V Power Control relay - Left
    PSXOutput(BACKLIGHT,gT137),                                            // Backlight - Right
    PSXOutput(GENERAL_OUT,dimRelayK2a),                                    // 5V Power Control relay - Left
    PSXOutput(GENERAL_OUT,dimRelayK2a)                                     // 12V Relay Power
};

ARINCBus busLeft=ARINCBus(1,LOWSPEED);
ARINCBus busRight=ARINCBus(0,LOWSPEED);
ARINCECP ecpLeft=ARINCECP(0);   //0 is CPT
ARINCECP ecpRight=ARINCECP(1);  //1 is FO

//==========================================================================================================
//  SETUP - Runs once - intialises all items
//==========================================================================================================
void setup() {
	SETUP_INIT();                                                     	// Essential - stop watchdog, begin SPI
	SETUP_NOTIFY();
	SETUP_SWITCH_INPUTS();                                                // Setup Digital Switches and Arrays
	SETUP_DIGITAL_OUTPUTS();                                              // Setup Digital Outputs and Arrays
	SETUP_ARINC_BUS(busLeft);
	SETUP_ARINC_BUS(busRight);
	SETUP_NETWORKING();                                                   // Start PSX Ethernet client
	MANUAL_SET_OUTPUT(4,4095);  // 12V master power to relay
	UPDATE_DIGITAL_OUTPUTS();
	SETUP_WATCHDOG();                                                     // Enable watchdog timer to catch 'Hang'
}

//==========================================================================================================
//  MAIN LOOP - Loops continuously
//==========================================================================================================
void loop(){
 if (dataAvailable){                                                       // Flag - We have  Ethernet data - lets process!

    CHECK_SYSTEM_COMMANDS {                                                // Check for system commands and process (e.g. load1,2,3, id etc)
      UPDATE_SYSTEM();                                                     // Action any commands
      CHECK_SIT_LOAD();
      ONLOAD_RESET_DIGITAL();
    }

    CHECK_QS {    		                                           		// if a Qs received, process
      CHECK_LIGHT_VOLTAGES {UPDATE_LIGHTS();}
      CHECK_DIMTEST_VOLTAGES {UPDATE_DIMTEST();}
      if(qIndex==EfisActL){
        ecpLeft.storePsxData();
        if(ecpLeft.powered()){
          MANUAL_SET_OUTPUT(1,4095);  // 5V Left ON
        } else {
          MANUAL_SET_OUTPUT(1,0);     // 5V Left OFF
        }

      }else if(qIndex==EfisActR){
        ecpRight.storePsxData();
        if(ecpRight.powered()){
          MANUAL_SET_OUTPUT(3,4095);  // 5V Left ON
        } else {
          MANUAL_SET_OUTPUT(3,0);     // 5V Left OFF
        }
      }
    }

    CHECK_QI {                                                               // if a Qi received, process
    }

    CHECK_QH {                                                               // if a Qh received, process
    }

    CHECK_ADDON_COMMANDS();                                                  // Process any "addon=" commands - do after Q codes for speed.
    CLEANUP_NETWORK_DATA();                                                  // Resets Ethernet, cleaning up any recieved data
  }

  CHECK_ARINC_ECP(busLeft,ecpLeft);                                          // Check and update CP ECP
  CHECK_ARINC_ECP(busRight,ecpRight);                                        // Check and update FO ECP

  CHECK_DIGITAL_INPUTS();                                                    // Checks for interrupts on switches and encoders and action
  UPDATE_DIGITAL_OUTPUTS();                                                  // if outputs (Lights etc) require updating, sends update

  CHECK_FOR_NETWORK_DATA();      			                     		  // GET NEXT ETHERNET STREAM
  RESET_WATCHDOG();                                                          // Pat the WatchDog
}
```

---

## ARINCMCP
*From: ARINCMCP.h*

ARINC 429 Mode Control Panel (MCP/Autopilot) protocol handler for 744/757/767

### Methods

- `void afdsUpdate()` — Updates all ARINC output words from the PSX AFDS mode string (Qs434). Clears and rebuilds the FCC and TCC discrete words based on the current autopilot thrust, roll, pitch armed/active modes and CMD engage state.
- `void processAcState()` — Extracts TAS and altitude from the PSX PiBaHeAlTas string (Qs121). When the TAS changes, recalculates the internal speed conversion.
- `void processMiscData()` — Extracts IAS and OAT from the PSX MiscFltData string (Qs483). When either value changes, recalculates the internal Mach/IAS conversion.
- `long setPSXIndicators(uint8_t bindex, uint16_t _label, uint16_t shift)` — Sets a discrete bit in the appropriate PSX output word for a button press.
  - `bindex`: Index into the button state array for this button.
  - `_label`: Octal ARINC label of the word to update (e.g. LBL272).
  - `shift`: Bit position within that word to set.
  - Returns: The updated 32-bit ARINC word ready to send to the bus.
- `long setPSXValues(uint16_t _label, uint16_t shift)` — Updates a value word (speed, VS) from PSX data for transmission to the MCP.
  - `_label`: Octal ARINC label identifying the value type (LBL103=speed, LBL104=VS).
  - `shift`: Decimal value received from PSX.
  - Returns: The updated 32-bit ARINC word.
- `void checkAndUpdate(unsigned long rxword)` — Decodes an incoming ARINC word from the MCP and sends changes to PSX.
  - `rxword`: Raw 32-bit ARINC word received from the FCC bus.
- `void updateVs()` — Recalculates and updates the VS output word based on altitude change. Call periodically (e.g. every 2 s) to derive an approximate VS from the difference in altitude since the last call.
- `void timerSendAll(ARINCBus* _inbus)` — Sends all FCC words (speed, VS, discretes) to the given ARINCBus.
  - `_inbus`: Pointer to the ARINCBus (FCC bus) on which to transmit.
- `void timerSendMach(ARINCBus* _inbus)` — Sends the Mach and IAS speed words to the FCC bus.
  - `_inbus`: Pointer to the ARINCBus (FCC bus) on which to transmit.
- `void timerSendAllTcc(ARINCBus* _inbus)` — Sends the TCC discrete word (THR/SPD) to the TCC bus.
  - `_inbus`: Pointer to the ARINCBus (TCC bus) on which to transmit.
- `void timerSendHdg(ARINCBus* _inbus)` — Sends the heading word to the FCC bus.
  - `_inbus`: Pointer to the ARINCBus (FCC bus) on which to transmit.
- `void sendAll(SimARINCBus* _inbus, uint8_t _fccbus=0, uint8_t _tccbus=0)` — Sends all FCC and TCC words to a SimARINCBus.
  - `_inbus`: Pointer to the SimARINCBus.
  - `_fccbus`: Bus index for the FCC bus (default 0).
  - `_tccbus`: Bus index for the TCC bus (default 0).
- `void setARINCBus(SimARINCBus* thebus)` — Stores a pointer to the SimARINCBus for later use.
  - `thebus`: Pointer to the SimARINCBus instance.
- `void sendSpeed(SimARINCBus* thebus, uint8_t fccbus)` — Sends Mach and IAS speed words to the given SimARINCBus.
  - `thebus`: Pointer to the SimARINCBus.
  - `fccbus`: Bus index for the FCC bus.
- `void sendVs(SimARINCBus* thebus, uint8_t fccbus)` — Sends the VS word to the given SimARINCBus.
  - `thebus`: Pointer to the SimARINCBus.
  - `fccbus`: Bus index for the FCC bus.
- `void setWords(SimARINCBus* thebus, uint8_t fccbus=0, uint8_t _tccbus=1)` — Programs the SimARINC board with word timing for all MCP labels.
  - `thebus`: Pointer to the SimARINCBus.
  - `fccbus`: Bus index for the FCC bus (default 0).
  - `_tccbus`: Bus index for the TCC bus (default 1).

### Public Variables

- `int16_t currentVS` — Current vertical speed in ft/min derived from altitude change.
- `bool speedChangedFlag` — Set when the internal speed word has been updated and needs transmitting.

### Example sketch: MCP_MCP_And_EICAS.ino

```cpp
#include <Arduino.h>
#include <config.h>
//==========================================================================================================

// SimStack / Panel Info
// --------------------------
SIMSTACK_CODE(MCP); // 3 Numbers / Characters ONLY!                   		// Unique on Network.  ** Used for MAC address ** can be letters / numbers
SIMSTACK_DESCRIPTION(GLARE MCP And EICAS);                    	         // Panel Description displayed in Router - AS SHORT AS POSSIBLE

SIMSTACK_IP(192,168,25,114);                                             	// IP address of this SimStack
SERVER_IP(192,168,25,60);                                                	// IP of PSX Server
SERVER_PORT(10748);                                                     	// Port of PSX Server

SIMSTACK_ADDON_INPUT_BOARDS(0);                                         	// Number of INPUT addon boards - 1 to 4.  Do not include Foundation Board!
SIMSTACK_ADDON_OUTPUT_BOARDS(0);                                        	// Number of OUTPUT addon boards - 1 to 7.  Do not include Foundation Board!

#define NOTIFY_VARS												// Default: ON. Send 'notify=' string to server
#define SWITCHES                                       	               	// Include Switch code - Either Switches or CBs, not both!
#define LIGHTS                                         	               	// Include Lights code
#define HARD_RESET_D6
 /********************************************************************************************************
 *  CORE SYSTEM INCLUDES - DO NOT EDIT!                                                                  *
 *********************************************************************************************************
 *                                                                                                       *
 *  This must come AFTER the definitions above as they are referenced in the below                       *
 *  These are CRITICAL and must be included in all instances of code.                                    *
 *                                                                                                       */
 #include <SPI.h>                   // Required for many hardware interfaces                             *
 #include <Ethernet.h>              //                                                                   *
 #include <EthernetClient.h>        //                                                                   *
 #include <EEPROM.h>                //                                                                   *
 #include <utility/w5100.h>         // Improve timeout on the ethernet //CHEWS UP 50 BYTES!!!!!          *
 #include <PSXCommon.h>             // Common functions for almost all PSX Code.                         *
 #include <PSXPower.h>              // Master Dim and Test                                               *
 #include <PSXMCP23S17.h>           //                                                                   *
 #include <PSXSwitch.h>             //                                                                   *
 #include <PSXArray.h>              //                                                                   *
 #include <PSXInput.h>              //                                                                   *
 #include <PSXOutput.h>             //                                                                   *
 #include <Tlc5940.h>               //                                                                   *
 /*******************************************************************************************************/

 #include <ARINCBits.h>
 #include <ARINCBus.h>
 #include <ARINCWord.h>
 #include <ARINCMCP.h>

QS_VAR_ARRAY {&MdtVoltages,&LtVoltages,&MiscFltData,&PiBaHeAlTas};
QI_VAR_ARRAY {&McpWdoHdg,&McpWdoVs,&McpWdoAlt,&McpWdoSpd,&McpLcd};
QH_VAR_ARRAY {&LtIndTest,&McpPshCmdL,&McpPshCmdC,&McpPshCmdR,
			&McpPshThr,&McpPshSpd,&McpPshLnv,&McpPshVnv,&McpPshFlc,
			&McpPshHdgHld,&McpPshAltHld,&McpPshVs,&McpPshLoc,&McpPshApp};

//==========================================================================================================
// INPUTS AND OUTPUTS
//==========================================================================================================

//  INPUTS - Digital - Switches, Encoders etc
// ---------------------------------------------------------------------------------------------------------

PSXSwitch Inputs[]= {                         		// Array to hold all inputs - index in array is input pin
	PSXSwitch(SIMPLE,&EicasRcl,ON,1),				// Foundation Board Pin 1 - EICAS RECALL
	PSXSwitch(SIMPLE,&EicasCanc,ON,1),			// Foundation Board Pin 2 - EICAS CANCEL
	PSXSwitch(SIMPLE,&EicasElec,ON,1),			// Foundation Board Pin 3 - EICAS ELECTRICAL
	PSXSwitch(SIMPLE,&EicasGear,ON,1),			// Foundation Board Pin 4 - EICAS GEAR
	PSXSwitch(SIMPLE,&EicasDrs,ON,1),				// Foundation Board Pin 5 - EICAS DOORS
	PSXSwitch(SIMPLE,&EicasHyd,ON,1),				// Foundation Board Pin 6 - EICAS HYDRAULICS
	PSXSwitch(SIMPLE,&EicasEcs,ON,1),				// Foundation Board Pin 7 - EICAS ENVIRONMENTAL
	PSXSwitch(SIMPLE,&EicasFuel,ON,1),			// Foundation Board Pin 8 - EICAS FUEL
	PSXSwitch(SIMPLE,&EicasStat,ON,1),			// Foundation Board Pin 9 - EICAS STATUS
	PSXSwitch(SIMPLE,&EicasEng,ON,1),				// Foundation Board Pin 10 - EICAS ENGINES
	PSXSwitch(BLANKIN),						// Foundation Board Pin 11 -
	PSXSwitch(BLANKIN),						// Foundation Board Pin 12 -
	PSXSwitch(BLANKIN),						// Foundation Board Pin 13 -
	PSXSwitch(BLANKIN),						// Foundation Board Pin 14 -
	PSXSwitch(BLANKIN),						// Foundation Board Pin 15 -
	PSXSwitch(SIMPLE,&McpApDis,BOTH,0,1)			// Foundation Board Pin 16 -
};

//  OUTPUTS - Lights etc
// ---------------------------------------------------------------------------------------------------------

SET_OUTPUT_DEFAULTS();

// logicpower either nonDimC122 or nonDimC17

PSXOutput Outputs[] = {                          	// Create array of outputs - index=pin
    PSXOutput(BACKLIGHT,gT137),                  	// MCP Backlight (was gR7737d)
    PSXOutput(BACKLIGHT,gT137),                  	// MCP Backlight (was gR7737d)
    PSXOutput(GENERAL_OUT,gR7737d),              	// MCP MDT Ground - L
    PSXOutput(GENERAL_OUT,gR7737d),              	// MCP MDT Ground - R
    PSXOutput(GENERAL_OUT,dimRelayK4a),          	// MCP 28V DC IND PWR Left
    PSXOutput(GENERAL_OUT,nonDimC17),				// 28V DC logic - logicpower either nonDimC122 or nonDimC17
    PSXOutput(GENERAL_OUT,dimRelayK6b),          	// MCP 28V DC IND PWR Right
    PSXOutput(GENERAL_OUT,nonDimC17)				// 28V DC logic - logicpower either nonDimC122 or nonDimC17
};

ARINCBus FCCBus=ARINCBus(0,LOWSPEED);
ARINCBus TCCBus=ARINCBus(1,LOWSPEED);
ARINCMCP myMCP=ARINCMCP(3);

SSTimer FCCtimer=SSTimer(120);
SSTimer TCCtimer=SSTimer(100);
SSTimer Machtimer=SSTimer(40);

SSTimer VStimer=SSTimer(2000);
bool ispowered=false;

//==========================================================================================================
//  SETUP - Runs once - intialises all items
//==========================================================================================================
void setup() {
	SETUP_INIT();                                                            // Essential - stop watchdog, begin SPI
	SETUP_NOTIFY();
	SETUP_SWITCH_INPUTS();                                                   // Setup Digital Switches and Arrays
	SETUP_DIGITAL_OUTPUTS();                                                 // Setup Digital Outputs and Arrays
	SETUP_ARINC_BUS(FCCBus);
	SETUP_ARINC_BUS(TCCBus);
	SETUP_NETWORKING();                                                      // Start PSX Ethernet client
	SETUP_WATCHDOG();                                                        // Enable watchdog timer to catch 'Hang'
}

//==========================================================================================================
//  MAIN LOOP - Loops continuously
//==========================================================================================================
void loop(){
 if (dataAvailable){                                                      	// Flag - We have  Ethernet data - lets process!

    CHECK_SYSTEM_COMMANDS {                                                // Check for system commands and process (e.g. load1,2,3, id etc)
      UPDATE_SYSTEM();                                                     // Action any commands
      if(loadComplete){
        client.println(F("demand=Qs483"));                                 // Misc Fligth Data
      }
      CHECK_SIT_LOAD();
      ONLOAD_RESET_DIGITAL();
    }

    CHECK_QS {    		                                          		// if a Qs received, process
      CHECK_LIGHT_VOLTAGES {UPDATE_LIGHTS();}
      CHECK_DIMTEST_VOLTAGES {UPDATE_DIMTEST();}

	 if (qIndex==PiBaHeAlTas){myMCP.processAcState();}
      else if(qIndex==MiscFltData){myMCP.processMiscData();}

      setMcpPower();											// if the lt variable changes, perform additional check for MCP
    }

    CHECK_QI{                                                             	// if a Qi received, process
      if(qIndex==McpWdoSpd){
        myMCP.setPSXValues(LBL103, atoi(qChars));
      } else if (qIndex==McpWdoVs) {
        FCCBus.sendData(myMCP.setPSXValues(LBL104, atoi(qChars)));
      }
    }

    CHECK_QH {                                                              // if a Qh received, process
      CHECK_DIMTEST_SWITCH {
      	mdtLogic();
      }
      else if (qIndex==McpPshCmdL){
        FCCBus.sendData(myMCP.setPSXIndicators(0,LBL272,25));
      } else if (qIndex==McpPshCmdC){
        FCCBus.sendData(myMCP.setPSXIndicators(1,LBL272,23));
      }else if (qIndex==McpPshCmdR) {
        FCCBus.sendData(myMCP.setPSXIndicators(2,LBL272,24));
      }else if (qIndex==McpPshThr) {
        TCCBus.sendData(myMCP.setPSXIndicators(3,LBL262,15));
      }else if (qIndex==McpPshSpd) {
        TCCBus.sendData(myMCP.setPSXIndicators(4,LBL262,14));
      }else if (qIndex==McpPshLnv) {
        FCCBus.sendData(myMCP.setPSXIndicators(5,LBL273,10));
      }else if (qIndex==McpPshVnv) {
        FCCBus.sendData(myMCP.setPSXIndicators(6,LBL273,11));
      }else if (qIndex==McpPshFlc) {
        FCCBus.sendData(myMCP.setPSXIndicators(7,LBL274,21));
      }else if (qIndex==McpPshHdgHld) {
        FCCBus.sendData(myMCP.setPSXIndicators(8,LBL275,25));
      }else if (qIndex==McpPshVs) {
        FCCBus.sendData(myMCP.setPSXIndicators(9,LBL274,23));
      }else if (qIndex==McpPshLoc) {
        FCCBus.sendData(myMCP.setPSXIndicators(11,LBL273,14));
      }else if (qIndex==McpPshApp) {
        FCCBus.sendData(myMCP.setPSXIndicators(12,LBL273,15));
      }else if (qIndex==McpPshAltHld) {
        FCCBus.sendData(myMCP.setPSXIndicators(10,LBL274,24));
      }
    }

    CHECK_ADDON_COMMANDS();                                                  // Process any "addon=" commands - do after Q codes for speed.
    CLEANUP_NETWORK_DATA();                                                  // Resets Ethernet, cleaning up any recieved data
  }

  if(FCCBus.RxAvailable()){
	unsigned long data=FCCBus.getData();
	if(!blockingFlag){myMCP.checkAndUpdate(data);}
  }

  // MCP function -timer. if elapsed send from here on the bus.
  if(Machtimer.expired()){myMCP.timerSendMach(&FCCBus);}
  if(TCCtimer.expired()){myMCP.timerSendAllTcc(&TCCBus);}
  if(VStimer.expired()){myMCP.updateVs();}
  if(FCCtimer.expired()){myMCP.timerSendAll(&FCCBus);}

  CHECK_DIGITAL_INPUTS();                                                    // Checks for interrupts on switches and encoders and action
  UPDATE_DIGITAL_OUTPUTS();                                                  // if outputs (Lights etc) require updating, sends update

  CHECK_FOR_NETWORK_DATA();      			                     		  // GET NEXT ETHERNET STREAM
  RESET_WATCHDOG();                                                          // Pat the WatchDog
}

/*
 * Check the power circuits - if circuitfor MCP is powered, turn power on, else turn off
 *
 * Also updates indicator light brightness
 *
 */
void setMcpPower(){

	int PWMVal=0;
	long int _pwmval1=0L;
	long int _pwmval2=0L;
	if(!blockingFlag){
	//Logic Power
	if(mDT.getvoltage(nonDimC122)>100){PWMVal=4095;}
	MANUAL_SET_OUTPUT(5,PWMVal);										// Set power for Logic L
	MANUAL_SET_OUTPUT(7,PWMVal); 										// Set power for Logic R

	//Indicator Power
	_pwmval1= (((mDT.getvoltage(dimRelayK4a) * 4095L)/1000L));				// MCP has 2 circuits - first power circuit
     _pwmval2= (((mDT.getvoltage(dimRelayK6b) * 4095L)/1000L));				// second power circuit
	MANUAL_SET_OUTPUT(4,_pwmval1);									// Set power for Indicators L
  	MANUAL_SET_OUTPUT(6,_pwmval2);  									// Set power for indicators R
	}
}

/*
 *	When the MDT switch is pushed to Test we need to activate the MDT by grounding the two inputs
 *   Master Dim /Test switch LtIndTest
 */

void mdtLogic(){

	uint16_t PWMVal=0;
	if(atoi(qChars)==1){PWMVal=4095;}                               			// Test pushed, ground MDT
     MANUAL_SET_OUTPUT(2,PWMVal);      									// Set power for MDT Left circuit
     MANUAL_SET_OUTPUT(3,PWMVal);      									// Set power for MDT Right circuit

}
```

---

## ARINCMCP73X
*From: ARINCMCP73X.h*

ARINC 429 MCP interface for 737 XPlane integration.

### Methods

- `long setSimValues(uint16_t _label, uint16_t shift)` — Update a simulator value word for the given ARINC label.
  - `_label`: Octal label identifying which word to update (e.g. LBL103 for speed).
  - `shift`: The new value to encode into the word.
  - Returns: The updated 32-bit ARINC word.
- `void checkAndUpdate(unsigned long rxword)` — Parse an inbound ARINC word from the MCP and update the simulator.
  - `rxword`: The 32-bit ARINC word received from the hardware MCP.
- `void updateVs(int16_t spd)` — Update the vertical speed value sent to the MCP.
  - `spd`: Vertical speed in feet per minute.
- `void updateSpd(int16_t _vk)` — Update the airspeed value sent to the MCP.
  - `_vk`: Speed in knots IAS (or mach x1000 if in Mach mode).
- `void sendAll()` — Transmit all FCC-to-MCP words across the assigned bus.
- `void setARINCBus(SimARINCBus* thebus)` — Assign the SimARINCBus instance used for transmission.
  - `thebus`: Pointer to the SimARINCBus to use.
- `void sendSpeed(SimARINCBus* thebus, uint8_t fccbus)` — Retransmit speed words (Mach and KIAS) via the given bus.
  - `thebus`: Pointer to the SimARINCBus.
  - `fccbus`: Bus index to transmit on.
- `void sendVs(SimARINCBus* thebus, uint8_t fccbus)` — Retransmit the vertical speed word via the given bus.
  - `thebus`: Pointer to the SimARINCBus.
  - `fccbus`: Bus index to transmit on.
- `void setWords(SimARINCBus* thebus, uint8_t fccbus=0, uint8_t _tccbus=1)` — Configure per-label transmit timing on the SimARINC board.
  - `thebus`: Pointer to the SimARINCBus.
  - `fccbus`: FCC bus index (default 0).
  - `_tccbus`: TCC bus index (default 1).
- `long setMCPIndicators(int index, byte lbl, int shift)` — Update a discrete mode bit in an MCP indicator word.
  - `index`: Unused index parameter (discrete vars are used directly).
  - `lbl`: Octal label of the word to update (e.g. LBL271, LBL272).
  - `shift`: Bit position within the word to set.
  - Returns: The updated 32-bit ARINC word.
- `void setVsWdo(uint16_t _vp)` — Set the VS window open/close state (bit 21 of word 274).
  - `_vp`: 1 to activate VS window, 0 to deactivate.
- `void setSpdWdo(uint16_t _vw)` — Open or close the speed window on the MCP display.
  - `_vw`: 1 to close the window, 0 to open.
- `void isMach(uint16_t _im)` — Set IAS/Mach display mode on the MCP (bit 23 of word 274).
  - `_im`: 1 = IAS mode, 0 = Mach mode.

### Public Variables

- `int16_t currentMach` — Current selected Mach value (x1000).
- `int16_t currentIAS` — Current selected IAS in knots.
- `int16_t currentAlt` — Current selected altitude in feet.
- `int16_t currentVS` — Current selected vertical speed in feet per minute.
- `bool speedChangedFlag` — Set when the internal speed has changed and must be retransmitted.

---

## ARINCRCP
*From: ARINCRCP.h*

ARINC Radio Control Panel protocol handler for PSX 747-400.

### Methods

- `void setHFSens(long val, byte fromRad=RCPL)` — Store the HF sensitivity value received from the tuner and send to PSX if changed.
  - `val`: Sensitivity value (0–100).
  - `fromRad`: Source RCP identifier (RCPL, RCPC, or RCPR; default RCPL).
- `void setAM(bool state)` — Store the AM mode light state for the currently selected HF radio.
  - `state`: `true` if the AM light should be on.
- `long setPSXIndicators(uint16_t value)` — Apply PSX indicator bitmask to the internal status word (Label 270).
  - `value`: 16-bit PSX indicator bitmask (see class documentation for bit definitions).
  - Returns: The updated 32-bit ARINC Label 270 word.
- `void checkAndUpdate(unsigned long rxword)` — Decode an inbound ARINC word from the RCP hardware and update PSX.
  - `rxword`: The 32-bit ARINC word received from the bus.
- `long sendDataToRCP(uint8_t label, uint8_t sdi)` — Build and return a complete ARINC word for transmission to RCP hardware. Frequency data is taken from the internal stored-frequency array.
  - `label`: Octal label of the word to send (e.g. LBL030, LBL301).
  - `sdi`: Optional SDI for destination (default 0).
  - Returns: 32-bit ARINC word ready for transmission.
- `long sendFreqToRCP(uint8_t label, uint16_t freq, uint8_t sdi)` — Build and return a complete ARINC word for a specific frequency value.
  - `label`: Octal label of the word to send (e.g. LBL030, LBL301).
  - `freq`: Frequency to encode (VHF: strip leading 1, e.g. 18125 for 118.125 MHz).
  - `sdi`: Optional SDI for destination (default 0).
  - Returns: 32-bit ARINC word ready for transmission.

### Public Variables

- `bool AcarsEnabled`
- `bool AcarsActive`
- `uint8_t curSelVHF` — Currently selected VHF radio index (0=L, 1=R, 2=C).
- `byte _type` — Panel hardware type: 0 = BAE, 1 = Gables.

### Example sketch: RCP_3RCPs.ino

```cpp
#include <Arduino.h>
#include <config.h>
//==========================================================================================================

// SimStack / Panel Info
// --------------------------
SIMSTACK_CODE(RCP); // 3 Numbers / Characters ONLY!                   	// Unique on Network.  ** Used for MAC address ** can be letters / numbers
SIMSTACK_DESCRIPTION(RCP L C R);                                    		// Panel Description displayed in Router - AS SHORT AS POSSIBLE

SIMSTACK_IP(192,168,25,121);                            				// IP address of this SimStack
SERVER_IP(192,168,25,60);                                               	// IP of PSX Server
SERVER_PORT(10748);                                                     	// Port of PSX Server

SIMSTACK_ADDON_INPUT_BOARDS(0);                                         	// Number of INPUT addon boards - 1 to 4.  Do not include Foundation Board!
SIMSTACK_ADDON_OUTPUT_BOARDS(2);                                        	// Number of OUTPUT addon boards - 1 to 7.  Do not include Foundation Board!

// System Switches - Comment out to disable (OFF).
// ----------------------------
//#define DEBUG                                                          	// Default: OFF. Serial Debugger. If defined, Serial debugging is on. Comment out to disable debugger
#define SWITCHES                                                      	// Include Switch code - Either Switches or CBs, not both!
#define LIGHTS                                                        	// Include Lights code
#define ANALOG
#define NOTIFY_VARS
#define HARD_RESET_D6

 /********************************************************************************************************
 *  CORE SYSTEM INCLUDES - DO NOT EDIT!                                                                  *
 *********************************************************************************************************
 *                                                                                                       *
 *  This must come AFTER the definitions above as they are referenced in the below                       *
 *  These are CRITICAL and must be included in all instances of code.                                    *
 *                                                                                                       */
 #include <SPI.h>                   // Required for many hardware interfaces                             *
 #include <EEPROM.h>                //                                                                   *
 #include <Ethernet.h>              //                                                                   *
 #include <PSXCommon.h>             // Common functions for almost all PSX Code.                         *
 #include <PSXPower.h>              // Master Dim and Test                                               *
 #include <PSXMCP23S17.h>           //                                                                   *
 #include <PSXSwitch.h>             //                                                                   *
 #include <PSXAnalog.h>             //                                                                   *
 #include <PSXOutput.h>             //                                                                   *
 #include <Tlc5940.h>               //                                                                   *
 /*******************************************************************************************************/

#include <ARINCBus.h>
#include <ARINCRCP.h>

QS_VAR_ARRAY {&MdtVoltages, &LtVoltages};
QI_VAR_ARRAY {&IndicatorsRcpL, &IndicatorsRcpC, &IndicatorsRcpR};
QH_VAR_ARRAY {&LtIndTest};

//==========================================================================================================
// INPUTS AND OUTPUTS
//==========================================================================================================

//  INPUTS - Digital - Switches, Encoders etc
// ---------------------------------------------------------------------------------------------------------

PSXSwitch Inputs[]= {                         						// Array to hold all inputs - index in array is input pin
	PSXSwitch(GENERAL_IN),                    						// detect Freq Switch RCP C Pin 13
	PSXSwitch(GENERAL_IN),                   						// detect Pin 13
	PSXSwitch(GENERAL_IN),                    						// detect Pin 13
	PSXSwitch(SIMPLE,&LtIndTest,BOTH,-1,0),
	PSXSwitch(GENERAL_IN)

};

//  INPUTS - Analog
// ---------------------------------------------------------------------------------------------------------
// Inputs for HF Sense for each radio

PSXAnalog HfRcpL(OTHER_ANALOG,5);                 					// RCP L HF Sens Analog pin 5 (0 indexed) - 0-5V
//PSXAnalog HfRcpC(OTHER_ANALOG,7);                 	//C				// RCP C HF Sens Analog pin 6 (0 indexed) - 0-5V
PSXAnalog HfRcpR(OTHER_ANALOG,6);									// RCP R HF Sens Analog pin 7 (0 indexed) - 0-5V

uint16_t oldSensVal[]={0,0,0};

//  OUTPUTS - Lights etc
// ---------------------------------------------------------------------------------------------------------

SET_OUTPUT_DEFAULTS();

PSXOutput Outputs[] = {                                         			// Create array of outputs - index=pin
    // RCP - BacklightingL
	PSXOutput(BACKLIGHT,gR7737d),									// Foundation Pin 1 - 0 - Pin 38 RCP L 5V Backlighting
	PSXOutput(BACKLIGHT,gDivAislePnlT144),							// Foundation Pin 2 - 1 - Pin 38 RCP R 5V Backlighting
	PSXOutput(BACKLIGHT,gDivAislePnlT144),							// Foundation Pin 3 - 2 - Pin 38 RCP C 5V Backlighting
	PSXOutput(BLANKOUT,dimRelayK2a),								// Foundation Pin 4 - 3 - BLANK OUTPUT

	// RCP L
	PSXOutput(GENERAL_OUT),										// Foundation Pin 5 - 4 - Pin 40 - RCP 28V Power
	PSXOutput(GENERAL_OUT),										// Foundation Pin 6 - 5 - Pin 30 - Positon & Fail
	PSXOutput(GENERAL_OUT),										// Foundation Pin 7 - 6 - Pin 35 - MDT GND - Ground to activate MDT
	PSXOutput(OTHER,dimRelayK2a),									// Foundation Pin 8 - 7 - Pin 36 - MDT Supply (28V/12V)
	PSXOutput(GENERAL_OUT),										// Output Board Pin 1 - 8 - Pin 32 - ACARS MODE INPUT CMD
	PSXOutput(GENERAL_OUT),										// Output Board Pin 2 - 9 - Pin 34 - ACARS DEDICATED

	// RCP - R
	PSXOutput(GENERAL_OUT),										// Output Board Pin 3 - 10 - Pin 40 - RCP 28V Power
	PSXOutput(GENERAL_OUT),										// Output Board Pin 4 - 11 - Pin 31 - Position & Fail
	PSXOutput(GENERAL_OUT),										// Output Board Pin 5 - 12 - Pin 35 - MDT GND - Ground to activate MDT
	PSXOutput(OTHER,dimRelayK6a),									// Output Board Pin 6 - 13 - Pin 36 - MDT Supply (28V/12V)
	PSXOutput(GENERAL_OUT),										// Output Board Pin 7 - 14 - Pin 32 - ACARS MODE INPUT CMD
	PSXOutput(GENERAL_OUT),										// Output Board Pin 8 - 15 - Pin 34 - ACARS DEDICATED

	// RCP - C
	PSXOutput(GENERAL_OUT),										// Output Board Pin 9 - 16 - Pin 40 - RCP 28V Power
	PSXOutput(GENERAL_OUT),										// Output Board Pin 10 - 17 - Pin 30 - Position & Fail
	PSXOutput(GENERAL_OUT),										// Output Board Pin 11 - 18 - Pin 31 - Position & Fail
	PSXOutput(GENERAL_OUT),										// Output Board Pin 12 - 19 - Pin 35 - MDT GND - Ground to activate MDT
	PSXOutput(OTHER,dimRelayK4a),									// Output Board Pin 13 - 20 - Pin 36 - MDT Supply (28V/12V)
	PSXOutput(GENERAL_OUT),										// Output Board Pin 14 - 21 - Pin 32 - ACARS MODE INPUT CMD
	PSXOutput(GENERAL_OUT)										// Output Board Pin 15 - 22 - Pin 34 - ACARS DEDICATED

};

//  RCP ARINC SETUP
// ---------------------------------------------------------------------------------------------------------

ARINCBus myBus=ARINCBus(0,LOWSPEED);								// First ARINC Bus for all RCP data
ARINCBus myBus2=ARINCBus(1,LOWSPEED);								// Second ARINC bus for RCP R label 270 only
ARINCRCP myRCP=ARINCRCP(RCPL);

//  MISC VARIABLES
// ---------------------------------------------------------------------------------------------------------

//RCP 28V Logic Power Output Pins
const byte RCPL_POWER=4;
const byte RCPC_POWER=16;
const byte RCPR_POWER=10;

// RCP Fail Output Pins
const byte RCPL_FAIL=5;
const byte RCPC_FAIL=17;
const byte RCPC_FAIL1=18;
const byte RCPR_FAIL=11;

//RCP MDT Test Ground Output Pins
const byte RCPL_MDT_GND=6;
const byte RCPC_MDT_GND=19;
const byte RCPR_MDT_GND=12;

//RCP MDT Power Supply Pins
const byte RCPL_MDT_SUPPLY=7;
const byte RCPC_MDT_SUPPLY=20;
const byte RCPR_MDT_SUPPLY=13;

//RCP Backlight 5V Output Pins
const byte RCPL_BACKLIGHT=0;
const byte RCPC_BACKLIGHT=1;
const byte RCPR_BACKLIGHT=2;

// RCPL Fail Vars
bool RCPL_failflag=false;
bool RCPL_isfailed=false;
long RCPL_powertimer=millis();

// RCPC Fail Vars
bool RCPC_failflag=false;
bool RCPC_isfailed=false;
long RCPC_powertimer=millis();

// RCPR Fail Vars
bool RCPR_failflag=false;
bool RCPR_isfailed=false;
long RCPR_powertimer=millis();

//RCP ACARS Pins
const byte RCPL_ACARS_CMD=8;										// Output 5
const byte RCPL_ACARS_DED=9;										// Output 6
const byte RCPR_ACARS_CMD=14;										// Output 5
const byte RCPR_ACARS_DED=15;										// Output 6
const byte RCPC_ACARS_CMD=21;										// Output 5
const byte RCPC_ACARS_DED=22;										// Output 6
const byte RCPC_ACARS_DETECT=0;									//Input 0
//bool AcarsActive=false;

long hFSens=0L;
bool isDim=false;												// flag to allow us to skip HF checks when in Dim

//==========================================================================================================
//  SETUP - Runs once - intialises all items
//==========================================================================================================
void setup() {
	SETUP_INIT();                                                		// Essential - stop watchdog, begin SPI
	#ifdef DEBUG
	Serial.begin(115200);                                          		// if debug is enabled, start serial interface
	#endif
	SETUP_SWITCH_INPUTS();                                             	// Setup Digital Switches and Arrays
	SETUP_DIGITAL_OUTPUTS();                                              // Setup Digital Outputs and Arrays
     SETUP_ANALOG_INPUTS();
     analog_AntiJitter=10;
     SETUP_ARINC_BUS(myBus);
     SETUP_ARINC_BUS(myBus2);
	SETUP_NETWORKING();											// Start PSX Ethernet client
	SETUP_WATCHDOG();                                             		// Enable watchdog timer to catch 'Hang'

	// RCP L
//	MANUAL_SET_OUTPUT(RCPL_POWER, 4095);               				// Pull Logic High to provide power
	MANUAL_SET_OUTPUT(RCPL_FAIL, 4095);                   				// Pull fail pin high to prevent fail!
	MANUAL_SET_OUTPUT(RCPL_MDT_GND, 0);                  				// Pull MDT pin high to stop MDT
//	MANUAL_SET_OUTPUT(RCPL_MDT_SUPPLY, 4095);              			// Pull MDT pin high to stop MDT
	// RCP C
//	MANUAL_SET_OUTPUT(RCPC_POWER, 4095);                      			// Pull Logic High to provide power
	MANUAL_SET_OUTPUT(RCPC_FAIL, 4095);                    			// Pull fail pin high to prevent fail!
	MANUAL_SET_OUTPUT(RCPC_FAIL1, 4095);                    			// Pull fail pin high to prevent fail!
	MANUAL_SET_OUTPUT(RCPC_MDT_GND, 0);                          		// Pull MDT pin high to stop MDT
//	MANUAL_SET_OUTPUT(RCPC_MDT_SUPPLY, 4095);                   		// Pull MDT pin high to stop MDT
	// RCP R
//	MANUAL_SET_OUTPUT(RCPR_POWER, 4095);                      			// Pull Logic High to provide power
	MANUAL_SET_OUTPUT(RCPR_FAIL, 4095);                       			// Pull fail pin high to prevent fail!
	MANUAL_SET_OUTPUT(RCPR_MDT_GND, 0);                        			// Pull MDT pin high to stop MDT
//	MANUAL_SET_OUTPUT(RCPR_MDT_SUPPLY, 4095);              			// Pull MDT pin high to stop MDT

	//Set Dedicate ACARS
	MANUAL_SET_OUTPUT(RCPL_ACARS_DED, 4095);                        		// Ground circuit to dedicate ACARS
	MANUAL_SET_OUTPUT(RCPL_ACARS_CMD, 4095);                        		// Pull high to keep ACARS Active (GND sends ACARS to Stby)
	MANUAL_SET_OUTPUT(RCPR_ACARS_DED, 4095);                        		// Ground circuit to dedicate ACARS
	MANUAL_SET_OUTPUT(RCPR_ACARS_CMD, 4095);                        		// Pull high to keep ACARS Active (GND sends ACARS to Stby)
	MANUAL_SET_OUTPUT(RCPC_ACARS_DED, 4095);                        		// Ground circuit to dedicate ACARS
	MANUAL_SET_OUTPUT(RCPC_ACARS_CMD, 4095);                        		// Pull high to keep ACARS Active (GND sends ACARS to Stby)

	UPDATE_DIGITAL_OUTPUTS();

     myRCP.AcarsEnabled=true;
     myRCP.AcarsActive=true;

     //setPrescaler(PS_128);
}

//==========================================================================================================
//  MAIN LOOP - Loops continuously
//==========================================================================================================
void loop(){
 	if (dataAvailable){                                  				// Flag - We have  Ethernet data - lets process!
		CHECK_SYSTEM_COMMANDS {                             			// Check for system commands and process (e.g. load1,2,3, id etc)
      	UPDATE_SYSTEM();                        					// Action any commands
      	CHECK_SIT_LOAD();
    		}

		CHECK_QS {                          						// if a Qs received, process
	     	CHECK_LIGHT_VOLTAGES {UPDATE_LIGHTS();}
	      	CHECK_DIMTEST_VOLTAGES {UPDATE_DIMTEST();}
		}

		CHECK_QI {                                             		// if a Qi received, process
			// Check the fail state and call function to set pins accordingly
			if(qIndex==IndicatorsRcpL){ doRcpFail(&RCPL_failflag, &RCPL_isfailed, &RCPL_powertimer, &RCPL_FAIL, &RCPL_POWER, &RCPC_FAIL1);
			} else if(qIndex==IndicatorsRcpC){ doRcpFail(&RCPC_failflag, &RCPC_isfailed, &RCPC_powertimer, &RCPC_FAIL, &RCPC_POWER, &RCPC_FAIL1);
	    		} else if(qIndex==IndicatorsRcpR){ doRcpFail(&RCPR_failflag, &RCPR_isfailed, &RCPR_powertimer, &RCPR_FAIL, &RCPR_POWER, &RCPC_FAIL1);
	    		}
		}

		CHECK_QH {                               						// if a Qh received, process

			if(qIndex==LtIndTest){                        			     // Dim Test switch activated
				if(qChars[0]=='1'){									// Dim
					isDim=false;									// Start by removing Dim flag
					if(mDT.getvoltage(nonDimC122)>0){
						MANUAL_SET_OUTPUT(RCPL_MDT_GND, 4095);
                              MANUAL_SET_OUTPUT(RCPC_MDT_GND, 4095);
  	              		     MANUAL_SET_OUTPUT(RCPR_MDT_GND, 4095);
  	              		     isDim=true;								// Set Dim flag so we skip analog checks
                         } else {							               // if no Dim, Open all circuits
  	             	         MANUAL_SET_OUTPUT(RCPL_MDT_GND,  0);			// RCPL Open the MDT circuit
  					    MANUAL_SET_OUTPUT(RCPC_MDT_GND,  0);               // RCPC Open the MDT circuit
  					    MANUAL_SET_OUTPUT(RCPR_MDT_GND,  0);               // RCPR Open the MDT circuit
				     }
                    } else {
                    	MANUAL_SET_OUTPUT(RCPL_MDT_GND,  0);				// RCPL Open the MDT circuit
  					MANUAL_SET_OUTPUT(RCPC_MDT_GND,  0);                   // RCPC Open the MDT circuit
  					MANUAL_SET_OUTPUT(RCPR_MDT_GND,  0);                   // RCPR Open the MDT circuit
                    }
			}
		}

		CHECK_ADDON_COMMANDS();                            				// Process any "addon=" commands - do after Q codes for speed.
		CLEANUP_NETWORK_DATA();                             				// Resets Ethernet, cleaning up any recieved data
	}

  	CHECK_ARINC_RCP(myBus,myRCP);

	/**
	 *  Check RCP R, second ARINC Bus
	 *  we only want to check for the radio Selection words to set the current active
	 *  radio on RCP R, so filter for label 270 which is selected radios
	 */

  	if(!blockingFlag){
    		if(myBus2.RxAvailable()){
       		unsigned long data=myBus2.getData();
        		uint8_t inlbl=data&0xFF;
        		if(inlbl==LBL270){
        			myRCP.checkAndUpdate(data);
        		}
    		}
  	}

    	//Timer to powercycle RCP once when FAIL state changes otherwis FAIL doesn't occur or can't be reset
     checkRcpFailTimer(&RCPL_failflag, &RCPL_powertimer, &RCPL_POWER);
     checkRcpFailTimer(&RCPC_failflag, &RCPC_powertimer, &RCPC_POWER);
     checkRcpFailTimer(&RCPR_failflag, &RCPR_powertimer, &RCPR_POWER);

	// Check HF Sense - if analog input value has changed
	// only check when not in 'Dim' to ensure there is no EMF issues
	checkHF();

	// Check Manual Inputs	- Swap ACARS discrete
	CHECK_DIGITAL_INPUTS();     									// Checks for interrupts on switches and encoders and action

	checkStbySwap();

	UPDATE_DIGITAL_OUTPUTS();                                    		// if outputs (Lights etc) require updating, sends update
	CHECK_FOR_NETWORK_DATA();                              			// GET NEXT ETHERNET STREAM
	RESET_WATCHDOG();                                            		// Pat the WatchDog
}

/**
 * Check HF
 */
void checkHF(){
	// Check HF Sense - if analog input value has changed
	// only check when not in 'Dim' to ensure there is no EMF issues
	if(isDim==false){
	    	hFSens=ANALOG_CHANGED(HfRcpL);
	    	if(hFSens!=9999){
	     	checkHF(hFSens,  106); //L
	     }

	    // not in use as Selected RAD U/S
	    // hFSens=ANALOG_CHANGED(HfRcpC);
	    //if(hFSens!=9999){
	    //		checkHF(hFSens,  108); //C
	    // }

	     hFSens=ANALOG_CHANGED(HfRcpR);
	       if(hFSens!=9999){
	      	checkHF(hFSens,  107);  //R
		}
     }
}

/**
 * Check Stby Swap
 */
void checkStbySwap(){
	if(generalInputFlag==true){
		int myState=MANUAL_GET_INPUT();
   		if(INTERRUPT_PIN()==2 || INTERRUPT_PIN()==1 || INTERRUPT_PIN()==0){
   			if(myState==1){swapAcarsActive();}

		} else if (INTERRUPT_PIN()==4){
			client.print("Qh");
			client.print(LtIndTest);
			if(myState){
				client.println ("=1");
				doMasterTest(true);
			} else {
				client.println ("=0");
				doMasterTest(false);
			}

		}
		generalInputFlag=false;
	}
}

/**
 * Grounds MDT pin to perform Test
 */
void doMasterTest(bool _active){
	if(_active){								// Dim
		if(mDT.getvoltage(nonDimC122)>0){MANUAL_SET_OUTPUT(RCPL_MDT_GND, 4095);}   // RCPL GND the MDT circuit
	     if(mDT.getvoltage(nonDimC122)>0){MANUAL_SET_OUTPUT(RCPC_MDT_GND, 4095);}   // RCPC GND the MDT circuit
	     if(mDT.getvoltage(nonDimC122)>0){MANUAL_SET_OUTPUT(RCPR_MDT_GND, 4095);}   // RCP R GND the MDT circuit
	} else {							                                      	// if no Dim, Open all circuits
	 	MANUAL_SET_OUTPUT(RCPL_MDT_GND,  0);								// RCPL Open the MDT circuit
		MANUAL_SET_OUTPUT(RCPC_MDT_GND,  0);                                       // RCPC Open the MDT circuit
		MANUAL_SET_OUTPUT(RCPR_MDT_GND,  0);                                       // RCPR Open the MDT circuit
	}
}

/*
 * Function to set the pins for failstate
 */
void doRcpFail(bool *_failflag, bool *_isfailed, long *_powertimer, const byte *_failPin, const byte *_pwrPin, const byte *_fail2Pin){

	if((atoi(qChars)&128)==128 && !*_isfailed ){        						// bit 128 is FAIL AND we have not already failed the RCP
		*_failflag=true;
		*_isfailed=true;
		*_powertimer=millis();
		MANUAL_SET_OUTPUT(*_failPin, 0);        							//  Open ID pins
		if(qIndex==IndicatorsRcpC){MANUAL_SET_OUTPUT(*_fail2Pin, 0);}   			//  Additional fail for RCPC only
		MANUAL_SET_OUTPUT(*_pwrPin, 0);       		     					// Remove power to force fail to take effect
	} else if((atoi(qChars)&128)!=128 && *_isfailed){      					// bit not set, but WAS in failed state
		*_isfailed=false;
		*_failflag=true;
		*_powertimer=millis();
		MANUAL_SET_OUTPUT(*_failPin,  4095);      							//  GND ID pins
		if(qIndex==IndicatorsRcpC){MANUAL_SET_OUTPUT(*_fail2Pin, 4095);} 		//  Additional GND for RCPC only
		MANUAL_SET_OUTPUT(*_pwrPin, 0);
	} else if((atoi(qChars)&512)!=512){MANUAL_SET_OUTPUT(*_pwrPin, 0); 			// Panel is OFF
	} else if((atoi(qChars)&512)==512){MANUAL_SET_OUTPUT(*_pwrPin, 4095); 		// Panel is ON
	}
}

/**
 * Function that checks failflag and reapplies power
 */
void checkRcpFailTimer(bool *_failflag, long *_powertimer, const byte *_pwrPin){
	if( *_failflag){
     	if(millis()- *_powertimer>1000){
     		MANUAL_SET_OUTPUT(*_pwrPin,  4095);
      		*_failflag=false;
		}
	}
}

/*
// ... (truncated)
```

---

## ARINCWXR
*From: ARINCWXR.h*

ARINC 429 weather radar panel interface for PSX.

### Methods

- `void checkAndUpdate(unsigned long rxword)` — Parse an inbound ARINC word from the WXR panel and update PSX.
  - `rxword`: The 32-bit ARINC word received from the bus (Label 270 is processed).
- `void setSide(uint8_t wxside)` — Set which side (Captain or FO) is the active WXR panel for this instance.
  - `wxside`: Side index: 0 = Captain, 1 = First Officer.

### Example sketch: XDR_Transponder_WXR.ino

```cpp
#include <Arduino.h>
#include <config.h>
//==========================================================================================================

// SimStack / Panel Info
// --------------------------
SIMSTACK_CODE(XDR); // 3 Numbers / Characters ONLY!                   		// Unique on Network.  ** Used for MAC address ** can be letters / numbers
SIMSTACK_DESCRIPTION(Transponder and Analog WXR);                    	     // Panel Description displayed in Router - AS SHORT AS POSSIBLE

SIMSTACK_IP(192,168,25,124);                                             	// IP address of this SimStack
SERVER_IP(192,168,25,60);                                               	// IP of PSX Server
SERVER_PORT(10748);                                                     	// Port of PSX Server

SIMSTACK_ADDON_INPUT_BOARDS(0);                                         	// Number of INPUT addon boards - 1 to 4.  Do not include Foundation Board!
SIMSTACK_ADDON_OUTPUT_BOARDS(0);                                        	// Number of OUTPUT addon boards - 1 to 7.  Do not include Foundation Board!

// System Switches - Comment out to disable (OFF).
// ----------------------------

#define NOTIFY_VARS												// Default: ON. Send 'notify=' string to server
#define SWITCHES                                       	               	// Include Switch code - Either Switches or CBs, not both!
#define LIGHTS                                         	               	// Include Lights code
#define ANALOG														// Include Analog code

 /********************************************************************************************************
 *  CORE SYSTEM INCLUDES - DO NOT EDIT!                                                                  *
 *********************************************************************************************************
 *                                                                                                       *
 *  This must come AFTER the definitions above as they are referenced in the below                       *                                                                             *
 *  These are CRITICAL and must be included in all instances of code.                                    *
 *                                                                                                       */
 #include <SPI.h>                   // Required for many hardware interfaces                             *
 #include <Ethernet.h>              //                                                                   *
 #include <EthernetClient.h>        //                                                                   *
 #include <EEPROM.h>                 //                                                                   *
 #include <utility/w5100.h>         // Improve timeout on the ethernet //CHEWS UP 50 BYTES!!!!!          *
 #include <PSXCommon.h>             // Common functions for almost all PSX Code.                         *
 #include <PSXPower.h>              // Master Dim and Test                                               *
 #include <PSXMCP23S17.h>           //                                                                   *
 #include <PSXAnalog.h>
 #include <PSXSwitch.h>             //                                                                   *
 #include <PSXInput.h>              //                                                                   *
 #include <PSXOutput.h>             //                                                                   *
 #include <Tlc5940.h>               //                                                                   *
 /*******************************************************************************************************/

 #include <ARINCBits.h>
 #include <ARINCBus.h>
 #include <ARINCWord.h>
 #include <ARINCXpdr.h>

QS_VAR_ARRAY {&MdtVoltages,&LtVoltages,&TcasPanStat};
QI_VAR_ARRAY {&PowerBits};
QH_VAR_ARRAY {};

//==========================================================================================================
// INPUTS AND OUTPUTS
//==========================================================================================================

//  INPUTS - Digital - Switches, Encoders etc
// ---------------------------------------------------------------------------------------------------------

PSSwitch Inputs[]= {                         	// Array to hold all inputs - index in array is input pin
	PSSwitch(GENERAL_IN,&TCAS_Stdby),        	// Foundation Board, Input 1 (0) - XPDR Standby A
	PSSwitch(GENERAL_IN,&TCAS_Stdby),        	// Foundation Board, Input 2 (1) - XPDR Standby B
	PSXSwitch(GENERAL_IN,&TCAS_Stdby),        	// Foundation Board, Input 3 (2) - WXR - Side L/R
	PSXSwitch(GENERAL_IN,&TCAS_Stdby),        	// Foundation Board, Input 4 (3) - WXR - TEST
	PSXSwitch(GENERAL_IN,&TCAS_Stdby),        	// Foundation Board, Input 5 (4) - WXR - WX
	PSXSwitch(GENERAL_IN,&TCAS_Stdby),        	// Foundation Board, Input 6 (5) - WXR - WX/TURB
	PSXSwitch(GENERAL_IN,&TCAS_Stdby),        	// Foundation Board, Input 7 (6) - WXR - MAP
	PSXSwitch(GENERAL_IN,&TCAS_Stdby)        	// Foundation Board, Input 8 (7) - WXR - GAIN AUTO
};

//WXR analogs
//	PSXAnalog tiltIn(OTHER_ANALOG,1);				// WXR - Tilt
//	PSXAnalog gainIn(OTHER_ANALOG,7);                 // WXR - Gain

//  OUTPUTS - Lights etc
// ---------------------------------------------------------------------------------------------------------

SET_OUTPUT_DEFAULTS();

PSXOutput Outputs[] = {                         	// Create array of outputs - index=pin
	PSXOutput(BACKLIGHT,gDivAislePnlT144),      	// Panel Backlight - Wx Radar
	PSXOutput(BACKLIGHT,gDivAislePnlT951),      	// Panel Backlight - Transponder

	PSXOutput(GENERAL_OUT,gR7737d),            	// XPDR - Power Control Relay 5v (115V relay - plug A -  XPDR L)
	PSXOutput(GENERAL_OUT,gR7737d),            	// XPDR - Power Control Relay 5v (115V relay - plug B -  XPDR R)

	PSXOutput(GENERAL_OUT,dimRelayK2b),         	// XPDR - 28V light supply (only fail light!)
	PSXOutput(GENERAL_OUT,gR7737d),             	// XPDR - MDT Ground

	PSXOutput(GENERAL_OUT,dimRelayK2b),          	// XPDR - Fail Light ground (Not required?)
	PSXOutput(GENERAL_OUT,dimRelayK2b)           	// XPDR - Fail Light ground (Not required?)
};

//  ARINC XPDR
// ---------------------------------------------------------------------------------------------------------

ARINCBus xpdrBusA=ARINCBus(0,LOWSPEED);			// XPDR - Bus A  - Left
ARINCBus xpdrBusB=ARINCBus(1,LOWSPEED);			// XPDR - Bus B - Right
ARINCXpdr myXpdr=ARINCXpdr(3);					// XPDR - type -3 - MATT
bool isfail=false;

// WXR data
// ---------------------------------------------------------------------------------------------------------

byte sysSel=0;
int oldMode=0;
int gain[]={0,0};
int tilt[]={0,0};

char* wxButOutL="FWTMG";
char* wxButOutR="FWTmG";
char* wxButOutC="ARE";

//bool isfail=false;							// flag to track whether fail light is lit
bool anachangeflag=false;     					// shows gain or tilt has changed

//==========================================================================================================
//  SETUP - Runs once - intialises all items
//==========================================================================================================
void setup() {
	SETUP_INIT();                                                             		// Essential - stop watchdog, begin SPI
	SETUP_NOTIFY();
	//SETUP_ANALOG_INPUTS();
	//analog_AntiJitter=10;
	SETUP_SWITCH_INPUTS();                                                    		// Setup Digital Switches and Arrays
	SETUP_DIGITAL_OUTPUTS();                                                  		// Setup Digital Outputs and Arrays
	SETUP_ARINC_BUS(xpdrBusA);
	SETUP_ARINC_BUS(xpdrBusB);
	SETUP_NETWORKING();                                                       		// Start PSX Ethernet client
	SETUP_WATCHDOG();                                                         		// Enable watchdog timer to catch 'Hang'
}

//==========================================================================================================
//  MAIN LOOP - Loops continuously
//==========================================================================================================
void loop(){
	if (dataAvailable){                                                      		// Flag - We have  Ethernet data - lets process!

		CHECK_SYSTEM_COMMANDS {                                               		// Check for system commands and process (e.g. load1,2,3, id etc)
			UPDATE_SYSTEM();                                                      // Action any commands
          	if(loadComplete==true){
               	checkXpdrSide();                                            		// Ensure xpdr is set to correct side to process data
			}
              CHECK_SIT_LOAD();

		}

		CHECK_QS {    		                                           			// if a Qs received, process
			CHECK_LIGHT_VOLTAGES {UPDATE_LIGHTS();}
			CHECK_DIMTEST_VOLTAGES {
				UPDATE_DIMTEST();

			 	if(isfail==true){		 						 			// if fail circuit is active
			     	unsigned long otp=((mDT.getvoltage(dimRelayK2b))*4095L)/999L;
			     	Tlc.set(4,otp); 										// Master 28V power for lamps
			     	updateLightFlag=true;
			 	}
			}

			if(qIndex==TcasPanStat){

		     	// Transponder power
		   		if(qChars[9]=='B'){	   										// B is blank => no power, so depower
		     		Tlc.set(4,0);											// Master 28V power for lamps
		     	}

		     	if(qChars[8]=='L'){	// indicates MDT - flip MDT circuit
		     		isfail=true;
		     		unsigned long otp=((mDT.getvoltage(dimRelayK2b))*4095L)/999L;
		     		Tlc.set(4,otp); 										// Master 28V power for lamps
		     		Tlc.set(5,4095);										// MDT on

		     	} else {
		     		isfail=false;
		     		Tlc.set(5,0);		     								// MDT off
		     		Tlc.set(4,0);											// Master 28V power for lamps
		     	}
		     	updateLightFlag=true;

		    	}
		}

		CHECK_QI {                                                             	// if a Qi received, process
			// Examine Power bits for transponder
			if(qIndex==PowerBits){
				if(((atol(qChars)>>17)&0x01)==1){								// If left bit set, set PWM on,
					MANUAL_SET_OUTPUT(2,4095);
				 	myXpdr.powered[0]=true;									// set flag in library for side switching tracking
				} else {
				 	MANUAL_SET_OUTPUT(2,0);
					myXpdr.powered[0]=false;
				}
				if(((atol(qChars)>>18)&0x01)==1){
					MANUAL_SET_OUTPUT(3,4095);
					myXpdr.powered[1]=true;
				} else {
				 	MANUAL_SET_OUTPUT(3,0);
				 	myXpdr.powered[1]=false;
				}
			}
		}

		CHECK_QH {                                                              	// if a Qh received, process
		}

		CHECK_ADDON_COMMANDS();                                                  	// Process any "addon=" commands - do after Q codes for speed.
		CLEANUP_NETWORK_DATA();                                                  	// Resets Ethernet, cleaning up any recieved data
	}

	CHECK_ARINC_XPDR_BUS(xpdrBusA,myXpdr,0);                                   		// Check and update  XPDR Left bus
	CHECK_ARINC_XPDR_BUS(xpdrBusB,myXpdr,1);                                   		// Check and update  XPDR Right bus

	CHECK_DIGITAL_INPUTS();

	/**
	 * Manual inputs are used for several things;
	 *
	 * - WXR buttons
	 * - XPDR standby detection for each 'side'
	 *
	 */
	if(generalInputFlag==true){
		int myState=MANUAL_GET_INPUT();
		int myPin=INTERRUPT_PIN();
		if(myPin==0 || myPin==1){                                      			// XPDR - Pins 5 and 6 are stby for A abd B sides
               byte outpin=myPin;
               // only update if the XPDR is active.
               if(myXpdr.powered[outpin]==true){
               	myXpdr.updateStby((myPin),myState);							// XPDR - update which sides are active and which mode
  			}
          	checkXpdrSide();												// after pin changes, check xpdr side
		}/* else if(myPin==2){
			sysSel=myState;												// WXR - set the active side
			client.println("Hello World");
		}*/
		if(myPin>1){													// WXR - its a mode change of the current side
			updateWxModes(myPin,myState);									// WXR - update the mode
//			client.print("MyPin:");
//			client.print(myPin);
//			client.print(" State:");
//			client.println(myState);
		}
		generalInputFlag=false;
	}

	// WXR - Check tilt
/*	uint16_t acheck=ANALOG_CHANGED(tiltIn);
    	if(acheck!=9999){
     	long val=(acheck-517L)*4713L;
     	val=val/(1010L-517L);
     	val=4713-val;
     	if(tilt[sysSel]!=val){
     		tilt[sysSel]=val;
     		sendWxKnobs();
     	}
     }
*/

     // WXR - Check gain
     /*acheck=ANALOG_CHANGED(gainIn);
    	if(acheck!=9999){
    		bool upflag=false;												// update required flag
    		int val=acheck;
    		if(val>1010){													// Is the GAIN knob in the Auto zone
    			wxButOutC[0]='a';											// Set WXR TILT to AUTO
			if(gain[sysSel]!=0){										// if we haven't set the auto flag
				gain[sysSel]=0;										// Set GAIN to 0
				upflag=true;
			}
    		} else {
    			wxButOutC[0]='A';											// Set WXT Tilt to Manual
     		int val=(acheck*12/1010);
     		val=6-val;
	     	if(gain[sysSel]!=val){
	     		gain[sysSel]=val;
	     		upflag=true;
	     	}
     	}
     	if(upflag){
     			sendWxKnobs();										// Call Knob set Routine
     			sendWxModes();										// Call Wx Mode Routine
     	}
    	}*/

	UPDATE_DIGITAL_OUTPUTS();                                                	// if outputs (Lights etc) require updating, sends update
	CHECK_FOR_NETWORK_DATA();      		   	                     			// GET NEXT ETHERNET STREAM
	RESET_WATCHDOG();                                                        	// Pat the WatchDog
}

/**
* Read the current Pin state and update the active side as required.
* Without this, we don't come up on situation load or respond to power busses correcty
*
*/
void checkXpdrSide(){
	uint16_t indat=Chip[0].port();
	myXpdr.updateStby(0,(indat>>0)&0x01);
	myXpdr.updateStby(1,(indat>>1)&0x01);
}
/**
 * WXR button states
 *
 * Sends Qs104 which contains the current button states for Radar L and R
 *
 */

/**
 * WXR button states
 *
 * Sends Qs104 which contains the current button states for Radar L and R
 *
 */

void updateWxModes(byte intpin, byte state){
	uint16_t InputState=Chip[0].port();						// Gets the state of ALL inputs on this chip

	if(((InputState >> 7) & 1)==1){
		wxButOutC[0]='a';
	} else {
		wxButOutC[0]='A';
	}

	// Set the active side - only processed when selector is moved!
	if(((InputState >> 2) & 1)==1){
		sysSel=1;
	} else {
		sysSel=0;
		client.println("sysEel=0");
	}
	if(sysSel==1){wxButOutC[1]='r';} else {wxButOutC[1]='R';} 						// select L / R

	if(sysSel==0){
		// update the pins on the selected side
		if(((InputState >> 6) & 1)==1){wxButOutL[3]='m';} else {wxButOutL[3]='M';}		// Map
		if(((InputState >> 5) & 1)==1){wxButOutL[2]='t';} else {wxButOutL[2]='T';}		// Wx + Turb
		if(((InputState >> 4) & 1)==1){wxButOutL[1]='w';} else {wxButOutL[1]='W';}		// Wx
		if(((InputState >> 3) & 1)==1){wxButOutC[2]='e';} else {wxButOutC[2]='E';}
	} else {
		if(((InputState >> 6) & 1)==1){wxButOutR[3]='m';} else {wxButOutR[3]='M';}		// Map
		if(((InputState >> 5) & 1)==1){wxButOutR[2]='t';} else {wxButOutR[2]='T';}		// Wx + Turb
		if(((InputState >> 4) & 1)==1){wxButOutR[1]='w';} else {wxButOutR[1]='W';}		// Wx
		if(((InputState >> 3) & 1)==1){wxButOutC[2]='e';} else {wxButOutC[2]='E';}
	}
	sendWxModes();
}

/**
 *
 *  WXR - Send current Wx modes
 *
 */
void sendWxModes(){
	client.print(F("Qs104="));
	client.print(wxButOutL);
	client.print(wxButOutC);
	client.println(wxButOutR);
}

/**
 * WXR - Sends tilt and gain values for the Wx radar. bot L and R
 *
 */
void sendWxKnobs(){
	char outbuff[30];
	sprintf(outbuff,"Qs105=%d;%d;%d;%d",tilt[0],gain[0],tilt[1],gain[1]);
	client.println(outbuff);
}
```

---

## ARINCWord
*From: ARINCWord.h*

ARINC 429 word container and codec.

### Methods

- `void setSSM(uint8_t ssm)` — Set the SSM field of the word, accounting for BCD (2-bit) or BNR (3-bit) encoding.
  - `ssm`: SSM value to set.
- `uint8_t getSSM()` — Get the SSM field of the word.
  - Returns: SSM value (2 bits for BCD, 3 bits for BNR).
- `void setSDI(uint8_t sdi)` — Set the SDI (Source/Destination Identifier) field.
  - `sdi`: SDI value (0–3).
- `uint8_t getSDI()` — Get the SDI field.
  - Returns: SDI value (0–3).
- `uint8_t getLabel()` — Get the label byte as stored in the word (octal, possibly bit-reversed).
  - Returns: Label byte.
- `uint16_t getRawLabel()` — Get the label as the human-readable integer (e.g. 270 for octal label 270).
  - Returns: Raw label integer.
- `void setBit(uint8_t bit, boolean state)` — Set or clear a single bit in the word.
  - `bit`: Bit position (0-based from LSB).
  - `state`: `true` to set, `false` to clear.
- `byte getBit(uint8_t bit)` — Read a single bit from the word.
  - `bit`: Bit position (0-based from LSB).
  - Returns: 1 if the bit is set, 0 if clear.
- `void setSpeed(uint8_t inspd)` — Set the bus-speed bit in the type settings byte.
  - `inspd`: HIGHSPEED or LOWSPEED.
- `void setWord(unsigned long word)` — Unconditionally replace the internal word value.
  - `word`: New 32-bit word value.
- `unsigned long getWord()` — Return the current 32-bit word value.
  - Returns: 32-bit ARINC 429 word.
- `void decodeLabel()` — Decode the label bits from the stored word and update the raw label cache.
- `boolean update(unsigned long rxdata)` — Compare an incoming word to the stored word; update if different. Does NOT validate the label.
  - `rxdata`: Incoming 32-bit word to compare.
  - Returns: `true` if the word changed.
- `boolean checkAndUpdate(unsigned long rxdata)` — Compare an incoming word to the stored word, checking label and SDI first. Updates the word only when label, SDI, and value all match expectations.
  - `rxdata`: Incoming 32-bit word.
  - Returns: `true` if the word changed.
- `uint8_t calcParity(unsigned long rxdata)` — Calculate the odd parity bit for a word.
  - `rxdata`: 32-bit word to evaluate.
  - Returns: Calculated parity bit (0 or 1).
- `boolean checkParity(unsigned long word)` — Verify that the stored parity bit matches the calculated parity.
  - `word`: 32-bit word to check.
  - Returns: `true` if parity is correct.
- `long decodeBcd(int _shift=0)` — Decode a BCD-encoded payload from the word.
  - `_shift`: Additional bit shift to apply before decoding (default 0).
  - Returns: Decoded long integer value.
- `long decodeBnr(uint8_t _sigbits=0)` — Decode a BNR-encoded (binary) payload from the word.
  - `_sigbits`: Number of significant data bits (excluding sign; default 0).
  - Returns: Decoded long integer value (includes sign bit as MSB).
- `void encodeBcd(uint16_t _inval, uint8_t shift=0)` — Encode an integer value into the word as BCD.
  - `_inval`: Value to encode.
  - `shift`: Additional bit shift for non-standard BCD placement (default 0).
- `void encodeBnr(long _inval, uint8_t sigbits=16)` — Encode an integer value into the word as BNR (binary).
  - `_inval`: Value to encode (signed, two's complement).
  - `sigbits`: Number of significant bits excluding sign (default 16).

### Example sketch: XDR_Transponder_WXR.ino

```cpp
#include <Arduino.h>
#include <config.h>
//==========================================================================================================

// SimStack / Panel Info
// --------------------------
SIMSTACK_CODE(XDR); // 3 Numbers / Characters ONLY!                   		// Unique on Network.  ** Used for MAC address ** can be letters / numbers
SIMSTACK_DESCRIPTION(Transponder and Analog WXR);                    	     // Panel Description displayed in Router - AS SHORT AS POSSIBLE

SIMSTACK_IP(192,168,25,124);                                             	// IP address of this SimStack
SERVER_IP(192,168,25,60);                                               	// IP of PSX Server
SERVER_PORT(10748);                                                     	// Port of PSX Server

SIMSTACK_ADDON_INPUT_BOARDS(0);                                         	// Number of INPUT addon boards - 1 to 4.  Do not include Foundation Board!
SIMSTACK_ADDON_OUTPUT_BOARDS(0);                                        	// Number of OUTPUT addon boards - 1 to 7.  Do not include Foundation Board!

// System Switches - Comment out to disable (OFF).
// ----------------------------

#define NOTIFY_VARS												// Default: ON. Send 'notify=' string to server
#define SWITCHES                                       	               	// Include Switch code - Either Switches or CBs, not both!
#define LIGHTS                                         	               	// Include Lights code
#define ANALOG														// Include Analog code

 /********************************************************************************************************
 *  CORE SYSTEM INCLUDES - DO NOT EDIT!                                                                  *
 *********************************************************************************************************
 *                                                                                                       *
 *  This must come AFTER the definitions above as they are referenced in the below                       *                                                                             *
 *  These are CRITICAL and must be included in all instances of code.                                    *
 *                                                                                                       */
 #include <SPI.h>                   // Required for many hardware interfaces                             *
 #include <Ethernet.h>              //                                                                   *
 #include <EthernetClient.h>        //                                                                   *
 #include <EEPROM.h>                 //                                                                   *
 #include <utility/w5100.h>         // Improve timeout on the ethernet //CHEWS UP 50 BYTES!!!!!          *
 #include <PSXCommon.h>             // Common functions for almost all PSX Code.                         *
 #include <PSXPower.h>              // Master Dim and Test                                               *
 #include <PSXMCP23S17.h>           //                                                                   *
 #include <PSXAnalog.h>
 #include <PSXSwitch.h>             //                                                                   *
 #include <PSXInput.h>              //                                                                   *
 #include <PSXOutput.h>             //                                                                   *
 #include <Tlc5940.h>               //                                                                   *
 /*******************************************************************************************************/

 #include <ARINCBits.h>
 #include <ARINCBus.h>
 #include <ARINCWord.h>
 #include <ARINCXpdr.h>

QS_VAR_ARRAY {&MdtVoltages,&LtVoltages,&TcasPanStat};
QI_VAR_ARRAY {&PowerBits};
QH_VAR_ARRAY {};

//==========================================================================================================
// INPUTS AND OUTPUTS
//==========================================================================================================

//  INPUTS - Digital - Switches, Encoders etc
// ---------------------------------------------------------------------------------------------------------

PSSwitch Inputs[]= {                         	// Array to hold all inputs - index in array is input pin
	PSSwitch(GENERAL_IN,&TCAS_Stdby),        	// Foundation Board, Input 1 (0) - XPDR Standby A
	PSSwitch(GENERAL_IN,&TCAS_Stdby),        	// Foundation Board, Input 2 (1) - XPDR Standby B
	PSXSwitch(GENERAL_IN,&TCAS_Stdby),        	// Foundation Board, Input 3 (2) - WXR - Side L/R
	PSXSwitch(GENERAL_IN,&TCAS_Stdby),        	// Foundation Board, Input 4 (3) - WXR - TEST
	PSXSwitch(GENERAL_IN,&TCAS_Stdby),        	// Foundation Board, Input 5 (4) - WXR - WX
	PSXSwitch(GENERAL_IN,&TCAS_Stdby),        	// Foundation Board, Input 6 (5) - WXR - WX/TURB
	PSXSwitch(GENERAL_IN,&TCAS_Stdby),        	// Foundation Board, Input 7 (6) - WXR - MAP
	PSXSwitch(GENERAL_IN,&TCAS_Stdby)        	// Foundation Board, Input 8 (7) - WXR - GAIN AUTO
};

//WXR analogs
//	PSXAnalog tiltIn(OTHER_ANALOG,1);				// WXR - Tilt
//	PSXAnalog gainIn(OTHER_ANALOG,7);                 // WXR - Gain

//  OUTPUTS - Lights etc
// ---------------------------------------------------------------------------------------------------------

SET_OUTPUT_DEFAULTS();

PSXOutput Outputs[] = {                         	// Create array of outputs - index=pin
	PSXOutput(BACKLIGHT,gDivAislePnlT144),      	// Panel Backlight - Wx Radar
	PSXOutput(BACKLIGHT,gDivAislePnlT951),      	// Panel Backlight - Transponder

	PSXOutput(GENERAL_OUT,gR7737d),            	// XPDR - Power Control Relay 5v (115V relay - plug A -  XPDR L)
	PSXOutput(GENERAL_OUT,gR7737d),            	// XPDR - Power Control Relay 5v (115V relay - plug B -  XPDR R)

	PSXOutput(GENERAL_OUT,dimRelayK2b),         	// XPDR - 28V light supply (only fail light!)
	PSXOutput(GENERAL_OUT,gR7737d),             	// XPDR - MDT Ground

	PSXOutput(GENERAL_OUT,dimRelayK2b),          	// XPDR - Fail Light ground (Not required?)
	PSXOutput(GENERAL_OUT,dimRelayK2b)           	// XPDR - Fail Light ground (Not required?)
};

//  ARINC XPDR
// ---------------------------------------------------------------------------------------------------------

ARINCBus xpdrBusA=ARINCBus(0,LOWSPEED);			// XPDR - Bus A  - Left
ARINCBus xpdrBusB=ARINCBus(1,LOWSPEED);			// XPDR - Bus B - Right
ARINCXpdr myXpdr=ARINCXpdr(3);					// XPDR - type -3 - MATT
bool isfail=false;

// WXR data
// ---------------------------------------------------------------------------------------------------------

byte sysSel=0;
int oldMode=0;
int gain[]={0,0};
int tilt[]={0,0};

char* wxButOutL="FWTMG";
char* wxButOutR="FWTmG";
char* wxButOutC="ARE";

//bool isfail=false;							// flag to track whether fail light is lit
bool anachangeflag=false;     					// shows gain or tilt has changed

//==========================================================================================================
//  SETUP - Runs once - intialises all items
//==========================================================================================================
void setup() {
	SETUP_INIT();                                                             		// Essential - stop watchdog, begin SPI
	SETUP_NOTIFY();
	//SETUP_ANALOG_INPUTS();
	//analog_AntiJitter=10;
	SETUP_SWITCH_INPUTS();                                                    		// Setup Digital Switches and Arrays
	SETUP_DIGITAL_OUTPUTS();                                                  		// Setup Digital Outputs and Arrays
	SETUP_ARINC_BUS(xpdrBusA);
	SETUP_ARINC_BUS(xpdrBusB);
	SETUP_NETWORKING();                                                       		// Start PSX Ethernet client
	SETUP_WATCHDOG();                                                         		// Enable watchdog timer to catch 'Hang'
}

//==========================================================================================================
//  MAIN LOOP - Loops continuously
//==========================================================================================================
void loop(){
	if (dataAvailable){                                                      		// Flag - We have  Ethernet data - lets process!

		CHECK_SYSTEM_COMMANDS {                                               		// Check for system commands and process (e.g. load1,2,3, id etc)
			UPDATE_SYSTEM();                                                      // Action any commands
          	if(loadComplete==true){
               	checkXpdrSide();                                            		// Ensure xpdr is set to correct side to process data
			}
              CHECK_SIT_LOAD();

		}

		CHECK_QS {    		                                           			// if a Qs received, process
			CHECK_LIGHT_VOLTAGES {UPDATE_LIGHTS();}
			CHECK_DIMTEST_VOLTAGES {
				UPDATE_DIMTEST();

			 	if(isfail==true){		 						 			// if fail circuit is active
			     	unsigned long otp=((mDT.getvoltage(dimRelayK2b))*4095L)/999L;
			     	Tlc.set(4,otp); 										// Master 28V power for lamps
			     	updateLightFlag=true;
			 	}
			}

			if(qIndex==TcasPanStat){

		     	// Transponder power
		   		if(qChars[9]=='B'){	   										// B is blank => no power, so depower
		     		Tlc.set(4,0);											// Master 28V power for lamps
		     	}

		     	if(qChars[8]=='L'){	// indicates MDT - flip MDT circuit
		     		isfail=true;
		     		unsigned long otp=((mDT.getvoltage(dimRelayK2b))*4095L)/999L;
		     		Tlc.set(4,otp); 										// Master 28V power for lamps
		     		Tlc.set(5,4095);										// MDT on

		     	} else {
		     		isfail=false;
		     		Tlc.set(5,0);		     								// MDT off
		     		Tlc.set(4,0);											// Master 28V power for lamps
		     	}
		     	updateLightFlag=true;

		    	}
		}

		CHECK_QI {                                                             	// if a Qi received, process
			// Examine Power bits for transponder
			if(qIndex==PowerBits){
				if(((atol(qChars)>>17)&0x01)==1){								// If left bit set, set PWM on,
					MANUAL_SET_OUTPUT(2,4095);
				 	myXpdr.powered[0]=true;									// set flag in library for side switching tracking
				} else {
				 	MANUAL_SET_OUTPUT(2,0);
					myXpdr.powered[0]=false;
				}
				if(((atol(qChars)>>18)&0x01)==1){
					MANUAL_SET_OUTPUT(3,4095);
					myXpdr.powered[1]=true;
				} else {
				 	MANUAL_SET_OUTPUT(3,0);
				 	myXpdr.powered[1]=false;
				}
			}
		}

		CHECK_QH {                                                              	// if a Qh received, process
		}

		CHECK_ADDON_COMMANDS();                                                  	// Process any "addon=" commands - do after Q codes for speed.
		CLEANUP_NETWORK_DATA();                                                  	// Resets Ethernet, cleaning up any recieved data
	}

	CHECK_ARINC_XPDR_BUS(xpdrBusA,myXpdr,0);                                   		// Check and update  XPDR Left bus
	CHECK_ARINC_XPDR_BUS(xpdrBusB,myXpdr,1);                                   		// Check and update  XPDR Right bus

	CHECK_DIGITAL_INPUTS();

	/**
	 * Manual inputs are used for several things;
	 *
	 * - WXR buttons
	 * - XPDR standby detection for each 'side'
	 *
	 */
	if(generalInputFlag==true){
		int myState=MANUAL_GET_INPUT();
		int myPin=INTERRUPT_PIN();
		if(myPin==0 || myPin==1){                                      			// XPDR - Pins 5 and 6 are stby for A abd B sides
               byte outpin=myPin;
               // only update if the XPDR is active.
               if(myXpdr.powered[outpin]==true){
               	myXpdr.updateStby((myPin),myState);							// XPDR - update which sides are active and which mode
  			}
          	checkXpdrSide();												// after pin changes, check xpdr side
		}/* else if(myPin==2){
			sysSel=myState;												// WXR - set the active side
			client.println("Hello World");
		}*/
		if(myPin>1){													// WXR - its a mode change of the current side
			updateWxModes(myPin,myState);									// WXR - update the mode
//			client.print("MyPin:");
//			client.print(myPin);
//			client.print(" State:");
//			client.println(myState);
		}
		generalInputFlag=false;
	}

	// WXR - Check tilt
/*	uint16_t acheck=ANALOG_CHANGED(tiltIn);
    	if(acheck!=9999){
     	long val=(acheck-517L)*4713L;
     	val=val/(1010L-517L);
     	val=4713-val;
     	if(tilt[sysSel]!=val){
     		tilt[sysSel]=val;
     		sendWxKnobs();
     	}
     }
*/

     // WXR - Check gain
     /*acheck=ANALOG_CHANGED(gainIn);
    	if(acheck!=9999){
    		bool upflag=false;												// update required flag
    		int val=acheck;
    		if(val>1010){													// Is the GAIN knob in the Auto zone
    			wxButOutC[0]='a';											// Set WXR TILT to AUTO
			if(gain[sysSel]!=0){										// if we haven't set the auto flag
				gain[sysSel]=0;										// Set GAIN to 0
				upflag=true;
			}
    		} else {
    			wxButOutC[0]='A';											// Set WXT Tilt to Manual
     		int val=(acheck*12/1010);
     		val=6-val;
	     	if(gain[sysSel]!=val){
	     		gain[sysSel]=val;
	     		upflag=true;
	     	}
     	}
     	if(upflag){
     			sendWxKnobs();										// Call Knob set Routine
     			sendWxModes();										// Call Wx Mode Routine
     	}
    	}*/

	UPDATE_DIGITAL_OUTPUTS();                                                	// if outputs (Lights etc) require updating, sends update
	CHECK_FOR_NETWORK_DATA();      		   	                     			// GET NEXT ETHERNET STREAM
	RESET_WATCHDOG();                                                        	// Pat the WatchDog
}

/**
* Read the current Pin state and update the active side as required.
* Without this, we don't come up on situation load or respond to power busses correcty
*
*/
void checkXpdrSide(){
	uint16_t indat=Chip[0].port();
	myXpdr.updateStby(0,(indat>>0)&0x01);
	myXpdr.updateStby(1,(indat>>1)&0x01);
}
/**
 * WXR button states
 *
 * Sends Qs104 which contains the current button states for Radar L and R
 *
 */

/**
 * WXR button states
 *
 * Sends Qs104 which contains the current button states for Radar L and R
 *
 */

void updateWxModes(byte intpin, byte state){
	uint16_t InputState=Chip[0].port();						// Gets the state of ALL inputs on this chip

	if(((InputState >> 7) & 1)==1){
		wxButOutC[0]='a';
	} else {
		wxButOutC[0]='A';
	}

	// Set the active side - only processed when selector is moved!
	if(((InputState >> 2) & 1)==1){
		sysSel=1;
	} else {
		sysSel=0;
		client.println("sysEel=0");
	}
	if(sysSel==1){wxButOutC[1]='r';} else {wxButOutC[1]='R';} 						// select L / R

	if(sysSel==0){
		// update the pins on the selected side
		if(((InputState >> 6) & 1)==1){wxButOutL[3]='m';} else {wxButOutL[3]='M';}		// Map
		if(((InputState >> 5) & 1)==1){wxButOutL[2]='t';} else {wxButOutL[2]='T';}		// Wx + Turb
		if(((InputState >> 4) & 1)==1){wxButOutL[1]='w';} else {wxButOutL[1]='W';}		// Wx
		if(((InputState >> 3) & 1)==1){wxButOutC[2]='e';} else {wxButOutC[2]='E';}
	} else {
		if(((InputState >> 6) & 1)==1){wxButOutR[3]='m';} else {wxButOutR[3]='M';}		// Map
		if(((InputState >> 5) & 1)==1){wxButOutR[2]='t';} else {wxButOutR[2]='T';}		// Wx + Turb
		if(((InputState >> 4) & 1)==1){wxButOutR[1]='w';} else {wxButOutR[1]='W';}		// Wx
		if(((InputState >> 3) & 1)==1){wxButOutC[2]='e';} else {wxButOutC[2]='E';}
	}
	sendWxModes();
}

/**
 *
 *  WXR - Send current Wx modes
 *
 */
void sendWxModes(){
	client.print(F("Qs104="));
	client.print(wxButOutL);
	client.print(wxButOutC);
	client.println(wxButOutR);
}

/**
 * WXR - Sends tilt and gain values for the Wx radar. bot L and R
 *
 */
void sendWxKnobs(){
	char outbuff[30];
	sprintf(outbuff,"Qs105=%d;%d;%d;%d",tilt[0],gain[0],tilt[1],gain[1]);
	client.println(outbuff);
}
```

---

## ARINCXpdr
*From: ARINCXpdr.h*

ARINC Transponder protocol handler for PSX 747-400.

### Methods

- `void checkAndUpdate(unsigned long rxword, byte _inbus=0)` — Parse an inbound ARINC word from the transponder and update PSX.
  - `rxword`: The 32-bit ARINC word received from the bus.
  - `_inbus`: Bus index (0 or 1) indicating which side the word came from.
- `uint16_t getCode()` — Return the current squawk code.
  - Returns: Four-digit squawk code as a uint16_t (e.g. 7700).
- `bool getAltRep()` — Return the altitude reporting state.
  - Returns: `true` if altitude reporting is active.
- `bool getAltDataSrc()` — Return the altitude data source selection.
  - Returns: `true` if the secondary altitude data source is selected.
- `bool getIdent()` — Return the ident button state.
  - Returns: `true` if IDENT is active.
- `void updateStby(byte _inbus, bool _state)` — Update the standby state for one transponder bus side.
  - `_inbus`: Bus index: 0 = side A, 1 = side B.
  - `_state`: Input pin state (0 = grounded/standby, 1 = active).
- `void updateFl(char fl)` — Update the F/L (Flight Level) button state received from PSX.
  - `fl`: Character indicating the F/L state: 'F' = pressed, 'N' = normal.
- `void setActiveSide(byte side)` — Set the active transponder side and send the updated code to PSX.
  - `side`: Side index: 1 = Left, 2 = Right.
- `void init()` — Initialise (or re-initialise) state and force transmission of all values to PSX.
- `void sendCode(bool override=false)` — Transmit the current squawk code and mode state to PSX.
  - `override`: If `true,` send regardless of which side is active.
- `void resetSide()` — Reset all ARINC word caches to force re-evaluation on next inbound word.

### Public Variables

- `ARINCWord _Word031` — ARINC Label 031 word instance (transponder code word).

### Example sketch: XDR_Transponder_WXR.ino

```cpp
#include <Arduino.h>
#include <config.h>
//==========================================================================================================

// SimStack / Panel Info
// --------------------------
SIMSTACK_CODE(XDR); // 3 Numbers / Characters ONLY!                   		// Unique on Network.  ** Used for MAC address ** can be letters / numbers
SIMSTACK_DESCRIPTION(Transponder and Analog WXR);                    	     // Panel Description displayed in Router - AS SHORT AS POSSIBLE

SIMSTACK_IP(192,168,25,124);                                             	// IP address of this SimStack
SERVER_IP(192,168,25,60);                                               	// IP of PSX Server
SERVER_PORT(10748);                                                     	// Port of PSX Server

SIMSTACK_ADDON_INPUT_BOARDS(0);                                         	// Number of INPUT addon boards - 1 to 4.  Do not include Foundation Board!
SIMSTACK_ADDON_OUTPUT_BOARDS(0);                                        	// Number of OUTPUT addon boards - 1 to 7.  Do not include Foundation Board!

// System Switches - Comment out to disable (OFF).
// ----------------------------

#define NOTIFY_VARS												// Default: ON. Send 'notify=' string to server
#define SWITCHES                                       	               	// Include Switch code - Either Switches or CBs, not both!
#define LIGHTS                                         	               	// Include Lights code
#define ANALOG														// Include Analog code

 /********************************************************************************************************
 *  CORE SYSTEM INCLUDES - DO NOT EDIT!                                                                  *
 *********************************************************************************************************
 *                                                                                                       *
 *  This must come AFTER the definitions above as they are referenced in the below                       *                                                                             *
 *  These are CRITICAL and must be included in all instances of code.                                    *
 *                                                                                                       */
 #include <SPI.h>                   // Required for many hardware interfaces                             *
 #include <Ethernet.h>              //                                                                   *
 #include <EthernetClient.h>        //                                                                   *
 #include <EEPROM.h>                 //                                                                   *
 #include <utility/w5100.h>         // Improve timeout on the ethernet //CHEWS UP 50 BYTES!!!!!          *
 #include <PSXCommon.h>             // Common functions for almost all PSX Code.                         *
 #include <PSXPower.h>              // Master Dim and Test                                               *
 #include <PSXMCP23S17.h>           //                                                                   *
 #include <PSXAnalog.h>
 #include <PSXSwitch.h>             //                                                                   *
 #include <PSXInput.h>              //                                                                   *
 #include <PSXOutput.h>             //                                                                   *
 #include <Tlc5940.h>               //                                                                   *
 /*******************************************************************************************************/

 #include <ARINCBits.h>
 #include <ARINCBus.h>
 #include <ARINCWord.h>
 #include <ARINCXpdr.h>

QS_VAR_ARRAY {&MdtVoltages,&LtVoltages,&TcasPanStat};
QI_VAR_ARRAY {&PowerBits};
QH_VAR_ARRAY {};

//==========================================================================================================
// INPUTS AND OUTPUTS
//==========================================================================================================

//  INPUTS - Digital - Switches, Encoders etc
// ---------------------------------------------------------------------------------------------------------

PSSwitch Inputs[]= {                         	// Array to hold all inputs - index in array is input pin
	PSSwitch(GENERAL_IN,&TCAS_Stdby),        	// Foundation Board, Input 1 (0) - XPDR Standby A
	PSSwitch(GENERAL_IN,&TCAS_Stdby),        	// Foundation Board, Input 2 (1) - XPDR Standby B
	PSXSwitch(GENERAL_IN,&TCAS_Stdby),        	// Foundation Board, Input 3 (2) - WXR - Side L/R
	PSXSwitch(GENERAL_IN,&TCAS_Stdby),        	// Foundation Board, Input 4 (3) - WXR - TEST
	PSXSwitch(GENERAL_IN,&TCAS_Stdby),        	// Foundation Board, Input 5 (4) - WXR - WX
	PSXSwitch(GENERAL_IN,&TCAS_Stdby),        	// Foundation Board, Input 6 (5) - WXR - WX/TURB
	PSXSwitch(GENERAL_IN,&TCAS_Stdby),        	// Foundation Board, Input 7 (6) - WXR - MAP
	PSXSwitch(GENERAL_IN,&TCAS_Stdby)        	// Foundation Board, Input 8 (7) - WXR - GAIN AUTO
};

//WXR analogs
//	PSXAnalog tiltIn(OTHER_ANALOG,1);				// WXR - Tilt
//	PSXAnalog gainIn(OTHER_ANALOG,7);                 // WXR - Gain

//  OUTPUTS - Lights etc
// ---------------------------------------------------------------------------------------------------------

SET_OUTPUT_DEFAULTS();

PSXOutput Outputs[] = {                         	// Create array of outputs - index=pin
	PSXOutput(BACKLIGHT,gDivAislePnlT144),      	// Panel Backlight - Wx Radar
	PSXOutput(BACKLIGHT,gDivAislePnlT951),      	// Panel Backlight - Transponder

	PSXOutput(GENERAL_OUT,gR7737d),            	// XPDR - Power Control Relay 5v (115V relay - plug A -  XPDR L)
	PSXOutput(GENERAL_OUT,gR7737d),            	// XPDR - Power Control Relay 5v (115V relay - plug B -  XPDR R)

	PSXOutput(GENERAL_OUT,dimRelayK2b),         	// XPDR - 28V light supply (only fail light!)
	PSXOutput(GENERAL_OUT,gR7737d),             	// XPDR - MDT Ground

	PSXOutput(GENERAL_OUT,dimRelayK2b),          	// XPDR - Fail Light ground (Not required?)
	PSXOutput(GENERAL_OUT,dimRelayK2b)           	// XPDR - Fail Light ground (Not required?)
};

//  ARINC XPDR
// ---------------------------------------------------------------------------------------------------------

ARINCBus xpdrBusA=ARINCBus(0,LOWSPEED);			// XPDR - Bus A  - Left
ARINCBus xpdrBusB=ARINCBus(1,LOWSPEED);			// XPDR - Bus B - Right
ARINCXpdr myXpdr=ARINCXpdr(3);					// XPDR - type -3 - MATT
bool isfail=false;

// WXR data
// ---------------------------------------------------------------------------------------------------------

byte sysSel=0;
int oldMode=0;
int gain[]={0,0};
int tilt[]={0,0};

char* wxButOutL="FWTMG";
char* wxButOutR="FWTmG";
char* wxButOutC="ARE";

//bool isfail=false;							// flag to track whether fail light is lit
bool anachangeflag=false;     					// shows gain or tilt has changed

//==========================================================================================================
//  SETUP - Runs once - intialises all items
//==========================================================================================================
void setup() {
	SETUP_INIT();                                                             		// Essential - stop watchdog, begin SPI
	SETUP_NOTIFY();
	//SETUP_ANALOG_INPUTS();
	//analog_AntiJitter=10;
	SETUP_SWITCH_INPUTS();                                                    		// Setup Digital Switches and Arrays
	SETUP_DIGITAL_OUTPUTS();                                                  		// Setup Digital Outputs and Arrays
	SETUP_ARINC_BUS(xpdrBusA);
	SETUP_ARINC_BUS(xpdrBusB);
	SETUP_NETWORKING();                                                       		// Start PSX Ethernet client
	SETUP_WATCHDOG();                                                         		// Enable watchdog timer to catch 'Hang'
}

//==========================================================================================================
//  MAIN LOOP - Loops continuously
//==========================================================================================================
void loop(){
	if (dataAvailable){                                                      		// Flag - We have  Ethernet data - lets process!

		CHECK_SYSTEM_COMMANDS {                                               		// Check for system commands and process (e.g. load1,2,3, id etc)
			UPDATE_SYSTEM();                                                      // Action any commands
          	if(loadComplete==true){
               	checkXpdrSide();                                            		// Ensure xpdr is set to correct side to process data
			}
              CHECK_SIT_LOAD();

		}

		CHECK_QS {    		                                           			// if a Qs received, process
			CHECK_LIGHT_VOLTAGES {UPDATE_LIGHTS();}
			CHECK_DIMTEST_VOLTAGES {
				UPDATE_DIMTEST();

			 	if(isfail==true){		 						 			// if fail circuit is active
			     	unsigned long otp=((mDT.getvoltage(dimRelayK2b))*4095L)/999L;
			     	Tlc.set(4,otp); 										// Master 28V power for lamps
			     	updateLightFlag=true;
			 	}
			}

			if(qIndex==TcasPanStat){

		     	// Transponder power
		   		if(qChars[9]=='B'){	   										// B is blank => no power, so depower
		     		Tlc.set(4,0);											// Master 28V power for lamps
		     	}

		     	if(qChars[8]=='L'){	// indicates MDT - flip MDT circuit
		     		isfail=true;
		     		unsigned long otp=((mDT.getvoltage(dimRelayK2b))*4095L)/999L;
		     		Tlc.set(4,otp); 										// Master 28V power for lamps
		     		Tlc.set(5,4095);										// MDT on

		     	} else {
		     		isfail=false;
		     		Tlc.set(5,0);		     								// MDT off
		     		Tlc.set(4,0);											// Master 28V power for lamps
		     	}
		     	updateLightFlag=true;

		    	}
		}

		CHECK_QI {                                                             	// if a Qi received, process
			// Examine Power bits for transponder
			if(qIndex==PowerBits){
				if(((atol(qChars)>>17)&0x01)==1){								// If left bit set, set PWM on,
					MANUAL_SET_OUTPUT(2,4095);
				 	myXpdr.powered[0]=true;									// set flag in library for side switching tracking
				} else {
				 	MANUAL_SET_OUTPUT(2,0);
					myXpdr.powered[0]=false;
				}
				if(((atol(qChars)>>18)&0x01)==1){
					MANUAL_SET_OUTPUT(3,4095);
					myXpdr.powered[1]=true;
				} else {
				 	MANUAL_SET_OUTPUT(3,0);
				 	myXpdr.powered[1]=false;
				}
			}
		}

		CHECK_QH {                                                              	// if a Qh received, process
		}

		CHECK_ADDON_COMMANDS();                                                  	// Process any "addon=" commands - do after Q codes for speed.
		CLEANUP_NETWORK_DATA();                                                  	// Resets Ethernet, cleaning up any recieved data
	}

	CHECK_ARINC_XPDR_BUS(xpdrBusA,myXpdr,0);                                   		// Check and update  XPDR Left bus
	CHECK_ARINC_XPDR_BUS(xpdrBusB,myXpdr,1);                                   		// Check and update  XPDR Right bus

	CHECK_DIGITAL_INPUTS();

	/**
	 * Manual inputs are used for several things;
	 *
	 * - WXR buttons
	 * - XPDR standby detection for each 'side'
	 *
	 */
	if(generalInputFlag==true){
		int myState=MANUAL_GET_INPUT();
		int myPin=INTERRUPT_PIN();
		if(myPin==0 || myPin==1){                                      			// XPDR - Pins 5 and 6 are stby for A abd B sides
               byte outpin=myPin;
               // only update if the XPDR is active.
               if(myXpdr.powered[outpin]==true){
               	myXpdr.updateStby((myPin),myState);							// XPDR - update which sides are active and which mode
  			}
          	checkXpdrSide();												// after pin changes, check xpdr side
		}/* else if(myPin==2){
			sysSel=myState;												// WXR - set the active side
			client.println("Hello World");
		}*/
		if(myPin>1){													// WXR - its a mode change of the current side
			updateWxModes(myPin,myState);									// WXR - update the mode
//			client.print("MyPin:");
//			client.print(myPin);
//			client.print(" State:");
//			client.println(myState);
		}
		generalInputFlag=false;
	}

	// WXR - Check tilt
/*	uint16_t acheck=ANALOG_CHANGED(tiltIn);
    	if(acheck!=9999){
     	long val=(acheck-517L)*4713L;
     	val=val/(1010L-517L);
     	val=4713-val;
     	if(tilt[sysSel]!=val){
     		tilt[sysSel]=val;
     		sendWxKnobs();
     	}
     }
*/

     // WXR - Check gain
     /*acheck=ANALOG_CHANGED(gainIn);
    	if(acheck!=9999){
    		bool upflag=false;												// update required flag
    		int val=acheck;
    		if(val>1010){													// Is the GAIN knob in the Auto zone
    			wxButOutC[0]='a';											// Set WXR TILT to AUTO
			if(gain[sysSel]!=0){										// if we haven't set the auto flag
				gain[sysSel]=0;										// Set GAIN to 0
				upflag=true;
			}
    		} else {
    			wxButOutC[0]='A';											// Set WXT Tilt to Manual
     		int val=(acheck*12/1010);
     		val=6-val;
	     	if(gain[sysSel]!=val){
	     		gain[sysSel]=val;
	     		upflag=true;
	     	}
     	}
     	if(upflag){
     			sendWxKnobs();										// Call Knob set Routine
     			sendWxModes();										// Call Wx Mode Routine
     	}
    	}*/

	UPDATE_DIGITAL_OUTPUTS();                                                	// if outputs (Lights etc) require updating, sends update
	CHECK_FOR_NETWORK_DATA();      		   	                     			// GET NEXT ETHERNET STREAM
	RESET_WATCHDOG();                                                        	// Pat the WatchDog
}

/**
* Read the current Pin state and update the active side as required.
* Without this, we don't come up on situation load or respond to power busses correcty
*
*/
void checkXpdrSide(){
	uint16_t indat=Chip[0].port();
	myXpdr.updateStby(0,(indat>>0)&0x01);
	myXpdr.updateStby(1,(indat>>1)&0x01);
}
/**
 * WXR button states
 *
 * Sends Qs104 which contains the current button states for Radar L and R
 *
 */

/**
 * WXR button states
 *
 * Sends Qs104 which contains the current button states for Radar L and R
 *
 */

void updateWxModes(byte intpin, byte state){
	uint16_t InputState=Chip[0].port();						// Gets the state of ALL inputs on this chip

	if(((InputState >> 7) & 1)==1){
		wxButOutC[0]='a';
	} else {
		wxButOutC[0]='A';
	}

	// Set the active side - only processed when selector is moved!
	if(((InputState >> 2) & 1)==1){
		sysSel=1;
	} else {
		sysSel=0;
		client.println("sysEel=0");
	}
	if(sysSel==1){wxButOutC[1]='r';} else {wxButOutC[1]='R';} 						// select L / R

	if(sysSel==0){
		// update the pins on the selected side
		if(((InputState >> 6) & 1)==1){wxButOutL[3]='m';} else {wxButOutL[3]='M';}		// Map
		if(((InputState >> 5) & 1)==1){wxButOutL[2]='t';} else {wxButOutL[2]='T';}		// Wx + Turb
		if(((InputState >> 4) & 1)==1){wxButOutL[1]='w';} else {wxButOutL[1]='W';}		// Wx
		if(((InputState >> 3) & 1)==1){wxButOutC[2]='e';} else {wxButOutC[2]='E';}
	} else {
		if(((InputState >> 6) & 1)==1){wxButOutR[3]='m';} else {wxButOutR[3]='M';}		// Map
		if(((InputState >> 5) & 1)==1){wxButOutR[2]='t';} else {wxButOutR[2]='T';}		// Wx + Turb
		if(((InputState >> 4) & 1)==1){wxButOutR[1]='w';} else {wxButOutR[1]='W';}		// Wx
		if(((InputState >> 3) & 1)==1){wxButOutC[2]='e';} else {wxButOutC[2]='E';}
	}
	sendWxModes();
}

/**
 *
 *  WXR - Send current Wx modes
 *
 */
void sendWxModes(){
	client.print(F("Qs104="));
	client.print(wxButOutL);
	client.print(wxButOutC);
	client.println(wxButOutR);
}

/**
 * WXR - Sends tilt and gain values for the Wx radar. bot L and R
 *
 */
void sendWxKnobs(){
	char outbuff[30];
	sprintf(outbuff,"Qs105=%d;%d;%d;%d",tilt[0],gain[0],tilt[1],gain[1]);
	client.println(outbuff);
}
```

---

## AS5048A
*From: AS5048A.h*

Driver for the AMS AS5048A (SPI) and AS5048B (I2C) 14-bit Hall-effect angle sensors.

### Methods

- `void setSPI(int divider)` — Set the SPI clock divider.
  - `divider`: SPI clock divider.
- `void init(byte id=0)` — Initialise the sensor and select its bus interface.
  - `id`: 0 selects SPI (AS5048A); a non-zero value is the 7-bit I2C address and selects I2C (AS5048B).
  - Note: SPI path configures the CS pin; I2C path calls `Wire.begin()` and stores the slave address.
- `void close()` — Close the SPI connection.
  - Note: Calls `SPI.end()`. The SPI library keeps an internal device counter, so each init() must be paired with exactly one close().
- `word read(word registerAddress)` — Read a 16-bit register from the sensor.
  - `registerAddress`: Register address (see the AS5048A_* / AS5048B_* constants).
  - Returns: Register contents with the parity and error bits masked off (14 data bits).
  - Note: Updates errorFlag from the response's error bit. SPI uses a two-frame exchange (command frame, then a NOP frame to read back).
- `word write(word registerAddress, word data)` — Write a 16-bit value to a register (SPI variant).
  - `registerAddress`: Register address to write.
  - `data`: 16-bit value to write.
  - Returns: The register value read back after the write (parity/error bits masked).
  - Note: Even parity is applied to both the command and data frames. The I2C write path is not implemented in the original library.
- `int getRotation()` — Get the shaft rotation relative to the configured zero position.
  - Returns: Signed angle in raw counts, roughly -8191..8191, wrapped across the ±180° boundary.
- `word getRawRotation()` — Get the raw absolute angle straight from the sensor.
  - Returns: Raw 14-bit angle, 0..16383.
  - Note: Reads the angle register appropriate to the active interface (SPI vs I2C).
- `byte getAntijitter()` — Get the configured anti-jitter threshold.
  - Returns: The anti-jitter value supplied to the constructor.
- `uint16_t getQcode()` — Get the associated PSX/ProSim variable code.
  - Returns: The qCode value (dereferenced from the pointer passed to the constructor).
- `word getState()` — Read the diagnostics + AGC register.
  - Returns: 16-bit DIAG_AGC register contents (all flag and AGC bits).
- `void printState()` — Print the diagnostics register (and any error) to `Serial`.
- `byte getGain()` — Get the automatic gain control (AGC) value.
  - Returns: AGC byte (low 8 bits of the DIAG_AGC register), 0..255.
- `word getErrors()` — Read and clear the sensor's error register.
  - Returns: The error flags read from AS5048A_CLEAR_ERROR_FLAG (reading clears them).
- `void setZeroPosition(word arg_position)` — Set the zero (reference) position.
  - `arg_position`: Raw position to treat as zero (taken modulo 0x3FFF).
- `word getZeroPosition()` — Get the current zero (reference) position.
  - Returns: The configured zero position in raw counts.
- `bool error()` — Report whether the last read() flagged an error.
  - Returns: true if the most recent read() saw the sensor's error bit set.

### Public Variables

- `*            byte is the AGC value` — Read the diagnostics + AGC register.
- `int oldval` — Last value (caller-managed scratch field).

### Example sketch: FSP_Flaps_Spoiler.ino

```cpp
#include <Arduino.h>
#include <config.h>
//==========================================================================================================

// SimStack / Panel Info
// --------------------------
SIMSTACK_CODE(FSP); // 3 Numbers / Characters ONLY!                     	// Unique on Network.  ** Used for MAC address ** can be letters / numbers
SIMSTACK_DESCRIPTION(Flaps - Speed Brake);                    	          	// Panel Description displayed in Router - AS SHORT AS POSSIBLE

SIMSTACK_IP(192,168,25,120);                                            	// IP address of this SimStack
SERVER_IP(192,168,25,60);                                              	    	// IP of PSX Server

SERVER_PORT(10748);                                                     	// Port of PSX Server

SIMSTACK_ADDON_INPUT_BOARDS(0);                                         	// Number of INPUT addon boards - 1 to 4.  Do not include Foundation Board!
SIMSTACK_ADDON_OUTPUT_BOARDS(0);                                        	// Number of OUTPUT addon boards - 1 to 7.  Do not include Foundation Board!

// System Switches - Comment out to disable (OFF).
// ----------------------------
#define SWITCHES                                       	              	// Include Switch code - Either Switches or CBs, not both!
#define OUTPUTS
#define LIGHTS                                                          	// General output code - currently subset of LIGHTS
#define NOTIFY_VARS
//#define HARD_RESET_D6

 /********************************************************************************************************
 *  CORE SYSTEM INCLUDES - DO NOT EDIT!                                                                  *
 *********************************************************************************************************
 *                                                                                                       *
 *  This must come AFTER the definitions above as they are referenced in the below                       *
 *  These are CRITICAL and must be included in all instances of code.                                    *
 *                                                                                                       */
 #include <SPI.h>                   // Required for many hardware interfaces                             *
 #include <Ethernet.h>              //                                                                   *
 #include <EthernetClient.h>        //                                                                   *
 #include <EEPROM.h>                //                                                                   *
 #include <utility/w5100.h>         // Improve timeout on the ethernet //CHEWS UP 50 BYTES!!!!!          *
 #include <PSXCommon.h>             // Common functions for almost all PSX Code.                         *
 #include <PSXPower.h>              // Master Dim and Test                                               *
 #include <PSXMCP23S17.h>           //                                                                   *
 #include <PSXSwitch.h>             //                                                                   *
 #include <PSXInput.h>              //                                                                   *
 #include <PSXOutput.h>             //                                                                   *
 #include <Tlc5940.h>               //                                                                   *
 #include <Wire.h>				 //														*
 #include <AS5048A.h>
 #include <AS5048B.h>
 /*******************************************************************************************************/
const uint16_t ReverseEnabled=9530;

// Notify Array to receive variable data
QS_VAR_ARRAY {&MdtVoltages,&LtVoltages};
QI_VAR_ARRAY {&SpdBrkAuto,&SpdBrkFltDet,&PowerBits};
QH_VAR_ARRAY {&ReverseEnabled};

// Custom include of our special rotary type

//==========================================================================================================
// INPUTS AND OUTPUTS
//==========================================================================================================
PSXSwitch Inputs[]= {
	PSXSwitch(GENERAL_IN),					// Foundation Board Input 1 (0) - Spoiler Stowed
	PSXSwitch(GENERAL_IN)					// Foundation Board Input 2 (1) - Spoiler Deployed
}

//  OUTPUTS - Lights etc
// ---------------------------------------------------------------------------------------------------------

SET_OUTPUT_DEFAULTS();

// Lights
PSXOutput Outputs[] = {                                                    // Create array of outputs - index=pin
	PSXOutput(GENERAL_OUT,dimRelayK2a),			// Foundation Board Output 1 (0) - SpdBrk Power Actuator Relay
	PSXOutput(GENERAL_OUT,dimRelayK2a),			// Foundation Board Output 2 (1) - SpdBrk Direction Relay
	PSXOutput(GENERAL_OUT,dimRelayK8b),			// Foundation Board Output 3 (2) - Spoiler Flight Detent Relay
	PSXOutput(GENERAL_OUT,dimRelayK8b),			// Foundation Board Output 4 (3) - Worktable Light Relay
	PSXOutput(GENERAL_OUT,dimRelayK8b)				// Foundation Board Output 5 (4) - Utility Light Relay
};

bool WorkTableLightPower=false;
bool UtilLightPower=false;

/*
 * The AS5048A will return an angle as a 14 bit value between -8191 and 8191
 *
 * arguments are:
 * - pointer to qCode (a unit16_t number) REQUIRED
 * - Chip select digital pin REQUIRED
 * - zero point  (default 0)
 * - antijitter  (default 0)
 *
 * NOTE ensure chip is powered at startup to prevent it spamming the SPI bus with noise and GND to the Stack
 *
 */

AS5048A angleSensor[]={
	AS5048A(&FlapLever,0,0,100),								// FLAPS zero point at -4564, anitjiter of 100
	AS5048A(&SpdBrkLever,0,1000,50)								// SPLR zero point at -4564, anitjiter of 100
};

int oldval[2]={0,0};                                 					// cache last values of two angle sensors

int spActuatorStatus=0;

// ******* Flaps *********

uint16_t  iFlapLever = 0;           // Flap lever position to be commanded to PSX
uint16_t  iFlapLeverOld = 99;       // Previous written Flap Lever command (avoid spamming PSX and the network)
uint16_t  iSpoiler=0;
uint16_t  iSpoilerOld=900;
uint16_t  SpoilerStowedSwitch=0;
uint16_t  SpoilerDeployedSwitch=0;
//==========================================================================================================
//  SETUP - Runs once - intialises all items
//==========================================================================================================
void setup() {
	SETUP_INIT();                                                       	// Essential - stop watchdog, begin SPI
	SETUP_NOTIFY();
	angleSensor[0].init(0x40);
	angleSensor[1].init(0x42);
	SETUP_SWITCH_INPUTS();
	SETUP_DIGITAL_OUTPUTS();
	SETUP_NETWORKING();                                                   // Start PSX Ethernet client
	SETUP_WATCHDOG();                                                   	// Enable watchdog timer to catch 'Hang'
}

//==========================================================================================================
// MAIN LOOP
//==========================================================================================================
// This is the ongoing running area of the program.  After running through 'setup' once,
// the program loops through loop() infinitely.
void loop(){

	if (dataAvailable){                                                      		// Flag - We have  Ethernet data - lets process!

		CHECK_SYSTEM_COMMANDS {                                                	// Check for system commands and process (e.g. load1,2,3, id etc)
			UPDATE_SYSTEM();                                                     	// Action any commands
			if(loadComplete){
				client.println(F("demand=Qi168"));                                 // Misc Fligth Data
				uint16_t InputState=Chip[0].port();						// Gets the state of ALL inputs on this chip
				if (((InputState >> 0) & 1)==1){SpoilerStowedSwitch=1;}				// Spoiler is Stowed
				if (((InputState >> 1) & 1)==1){SpoilerDeployedSwitch=1;}			// Spoiler is Deployed
			}
			CHECK_SIT_LOAD_BASIC();                           			     // If situation load just completed, initialise switch states (and send)
		}

		CHECK_QS {    		                                           			// if a Qs received, process
		}

		CHECK_QI {                                             				// if a Qi received, process
			if(qIndex==SpdBrkAuto){
				uint16_t SpdBrkAutovar=atoi(qChars);
				if((SpdBrkAutovar==0) && (spActuatorStatus!=0)){
					MANUAL_SET_OUTPUT(0,0);
					MANUAL_SET_OUTPUT(1,0);
					//client.print("Fully Retracted ");
					//client.println(SpdBrkAutovar);
					spActuatorStatus=0;
				}
				else if((SpdBrkAutovar==800) && (spActuatorStatus!=1)){
					MANUAL_SET_OUTPUT(0,4095);
					MANUAL_SET_OUTPUT(1,0);
					//client.print("Fully Extended ");
					//client.println(SpdBrkAutovar);
					spActuatorStatus=1;
					}
				else if((SpdBrkAutovar>0) && (SpdBrkAutovar<800) && (spActuatorStatus!=2)){
					MANUAL_SET_OUTPUT(1,4095);
					//client.print("Motor Active ");
					//client.println(SpdBrkAutovar);
					spActuatorStatus=2;
				}
			}
			else if(qIndex==SpdBrkFltDet){
				int SpdBrkFltDetvar=atoi(qChars);
				if(SpdBrkFltDetvar==0){
					MANUAL_SET_OUTPUT(2,0);
				}
				else if (SpdBrkFltDetvar==1){
					MANUAL_SET_OUTPUT(2,4095);
				}
			}
			else if (qIndex==PowerBits){
		    	WorkTableLightPower=(((atoi(qChars))>>1) & 0x01);			// Power for Work Table Lights - bit 2 (1)
		    	UtilLightPower=(((atoi(qChars))>>2) & 0x01);				// Power for Utility Lights - bit 3 (2)
		    		if(WorkTableLightPower){MANUAL_SET_OUTPUT(3,4095);}
		    		else {MANUAL_SET_OUTPUT(3,0);}
		    		if(UtilLightPower){MANUAL_SET_OUTPUT(4,4095);}
		    		else {MANUAL_SET_OUTPUT(4,0);}
		    	updateLightFlag=true;
			}
		}

		CHECK_QH {                                                    			// if a Qh received, process
	   	}

	CHECK_ADDON_COMMANDS();                                               	// Process any "addon=" commands - do after Q codes for speed.
	CLEANUP_NETWORK_DATA();                                               	// Resets Ethernet, cleaning up any recieved data

	}
 	CHECK_DIGITAL_INPUTS();

 	if(generalInputFlag){
 		if(INTERRUPT_PIN()==0){
 			int myState=MANUAL_GET_INPUT();
 			if (myState==1){SpoilerStowedSwitch=1;}
 			else{SpoilerStowedSwitch=0;}
 		}
 		if(INTERRUPT_PIN()==1){
 			int myState=MANUAL_GET_INPUT();
 			if (myState==1){SpoilerDeployedSwitch=1;}
 			else {SpoilerDeployedSwitch=0;}
 		}
 	}

	if(blockingFlag == false){
		checkFlaps();                                              				// get latest TLA from hardware
		checkSpeedBrake();                                               		// get latest speedbrake from hardware
	}

	UPDATE_DIGITAL_OUTPUTS();

	CHECK_FOR_NETWORK_DATA();      			                     			// GET NEXT ETHERNET STREAM
	RESET_WATCHDOG();                                                          	// Pat the Dog
}

/***
 * Speedbrake lever position sensor
 *
 * Read the AA5048 - if position has changed, send to PSX
 *
 * PSX Spoiler settings:
 *
 * DN: 0
 * ARM: 50
 * UP: 800
 *
 * DN 597
 * ARM: 797
 * FLT DET 1850
 * UP 2856
 *
 * BAD DATA 7194
 */
//void SetSpoilerSwitches();

void checkSpeedBrake(){
			//client.println(CHECK_AS5048A(angleSensor[1]));
		if (SpoilerStowedSwitch==1){iSpoiler=0;}
			//if (inval <= 799) {iSpoiler=0;} // Don't need this now we have a swtich
		else if (SpoilerStowedSwitch==0 && SpoilerDeployedSwitch==1){iSpoiler=50;}
			//else if ( (inval >799) && (inval <= 835) ) {iSpoiler=50;}	// Don't need this now we have a switch
		else if (SpoilerStowedSwitch==0 && SpoilerDeployedSwitch==0){

	long inval=(CHECK_AS5048A(angleSensor[1])+8194L);					// get the angle
		if(abs(inval-oldval[1])>(angleSensor[1].getAntijitter())){    		// if it has changed by more than antijitter
	 		oldval[1]=inval;
	 		if ( (inval > 835) && (inval <= 1850) ){
				uint16_t physrange=1850-835;
				iSpoiler=50+(325*(inval-835)/physrange);
			}
			else if ( (inval > 1856) && (inval < 2840) ){
				uint16_t physrange=2840-1856;
				iSpoiler=375+(325*(inval-1856)/physrange);
			}
			else if (inval > 2840 && inval<5000) {iSpoiler=800;}					//{client.println("Qh388=800");}
	          }
		}
     if (iSpoilerOld != iSpoiler){
     	iSpoilerOld = iSpoiler;
		client.print("Qh388=");
		client.println(iSpoilerOld);
	}
}

/**
 * Check and drive speedbrake
 * if we have a target, we drive
 */

//==========================================================================================================
//  FLAPS routine
//==========================================================================================================
//
//  Reads the value from the Flap Potentiometer on Pin iFlapPotPin into iFlapPot
//  Calculates the value of the desired setting according to PSX values 0 - 6 into iFlapLever
//  If a new setting is detected (compare with iFlapLeverOld) set old to new and write to PSX
//
//==========================================================================================================
void checkFlaps(){

	char outarr[30];
	long inval=CHECK_AS5048A(angleSensor[0]);//+8194;					// get the angle
	if(abs(inval-oldval[0])>(angleSensor[0].getAntijitter())){    		// if it has changed by more than antijitter
	 		oldval[0]=inval;
	 		//client.print("Flap Sensor: ");
	 		//client.print(oldval[0]);
	 		//client.print(" - ");
			//client.println(inval);

			//client.println(CHECK_AS5048A(angleSensor[0]));
	          if ( (inval > 2000) && (inval < 3300) ) iFlapLever = 0;		// 3UP 409 - 3505
	          if ( (inval > 3500) && (inval < 3800) ) iFlapLever = 1;		// 1   3100 - 3227
	          if ( (inval > 4000) && (inval < 4500) ) iFlapLever = 2;		// 5   2817 - 2959
	          if ( (inval > 4500) && (inval < 5000) ) iFlapLever = 3;		// 10  2508 - 2588
	          if ( (inval > 5400) && (inval < 5800) ) iFlapLever = 4;		// 20  2047 - 2148
	          if ( (inval > 6000) && (inval < 6400) ) iFlapLever = 5;		// 25  1303 - 1346
	          if   (inval > 6500)                     iFlapLever = 6;		// 30  300 - 364
	          if (iFlapLeverOld != iFlapLever){
				iFlapLeverOld = iFlapLever;
				sprintf(outarr,"Qh%d=%d",FlapLever,iFlapLever);	         	// build string to transmit
				client.println(outarr);
	     	}
		}
}
```

### Example sketch: read_angle.ino

```cpp
#include <Wire.h>     // required by AS5048A (I2C path); the IDE compiles libraries from the sketch's #includes
#include <AS5048A.h>

uint16_t angleQ = 0;                 // PSX qCode this sensor feeds
AS5048A sensor(&angleQ, 1);          // qCode pointer, then SPI CS on PA1 (Addon CS1)

void setup() {
    Serial.begin(115200);            // USB CDC
    sensor.init();                   // 0 = SPI mode (default)
    sensor.setZeroPosition(0);       // reference the current position as zero
}

void loop() {
    word raw = sensor.getRawRotation();   // raw 14-bit angle, 0..16383
    int  rot = sensor.getRotation();      // signed rotation about zero, ±8191

    Serial.print("raw=");
    Serial.print(raw);
    Serial.print("  rot=");
    Serial.println(rot);

    delay(1000);
}
```

---

## AS5048B
*From: AS5048B.h*

I2C driver for the AMS AS5048B 14-bit magnetic rotary encoder. Provides raw and unit-converted angle reads, an exponential moving average (computed on sine/cosine to avoid the 0°/360° discontinuity), and helpers for the sensor's OTP registers (zero position and programmable I2C address).

### Methods

- `void begin(void)` — Initialise the object; call once from setup().
- `void toggleDebug(void)` — Start / stop Serial debug output at any time.
- `void setClockWise(boolean cw = true)` — Select clockwise counting; default false = sensor-native CCW.
- `void progRegister(uint8_t regVal)` — Write the OTP programming-control register.
- `void doProg(void)` — Burn the slave-address value into OTP.
- `void doProgZero(void)` — Burn the zero-position value into OTP.
- `void addressRegW(uint8_t regVal)` — Write the I2C address register (changes the chip address).
- `uint8_t addressRegR(void)` — Read the I2C address register.
- `void setZeroReg(void)` — Set the zero position to the current angle.
- `void zeroRegW(uint16_t regVal)` — Write the zero-position register.
- `uint16_t zeroRegR(void)` — Read the zero-position register.
- `uint16_t angleRegR(void)` — Read the raw angle register.
- `uint8_t diagR(void)` — Read the diagnostics register.
- `uint16_t magnitudeR(void)` — Read the current CORDIC magnitude.
- `double angleR(int unit = U_RAW, boolean newVal = true)` — Read the angle (or reuse the last reading) converted to `unit.`
- `uint8_t getAutoGain(void)` — Read the automatic gain control (AGC) value.
- `uint8_t getDiagReg(void)` — Read the diagnostics register.
- `void updateMovingAvgExp(void)` — Take a measurement and feed the exponential moving average.
- `double getMovingAvgExp(int unit = U_RAW)` — Get the exponential moving average converted to `unit.`
- `void resetMovingAvgExp(void)` — Reset the exponential-moving-average state.

### Example sketch: read_simple_angle.ino

```cpp
/*!
    @file     read_simple_angle.ino
    @author   SOSAndroid (E. Ha.)
    @license  BSD (see license.txt)

	read a simple angle from AS5048B over I2C bus

    @section  HISTORY

    v1.0 - First release
*/
/**************************************************************************/

/**
 * @par SimStack note
 * Upstream SOSAndroid example, retained under its original BSD licence (above);
 * adapted by Simulator Solutions <john@simulatorsolutions.com.au> to the SimStack
 * AS5048B driver (class `AS5048B`, header `AS5048B.h`). The angle-unit constants
 * (U_RAW, U_DEG, ...) are supplied by AS5048B.h, which also pulls in `<Wire.h>`.
 */
#include <Wire.h>     // required by AS5048B (I2C); the IDE compiles libraries from the sketch's #includes
#include <AS5048B.h>

AS5048B mysensor;

void setup() {

	//Start serial
	Serial.begin(9600);
	while (!Serial) ; //wait until Serial ready

	//Start Wire object. Unneeded here as this is done (optionally) by the AS5048B object (see lib code - #define USE_WIREBEGIN_ENABLED)
	//Wire.begin();

	//init AS5048B object
	mysensor.begin();

	//consider the current position as zero
	mysensor.setZeroReg();

}

void loop() {
	//print to serial the raw angle and degree angle every 2 seconds
	//print 2 times the exact same angle - only one measurement
	Serial.print("Angle sensor raw : ");
	Serial.println(mysensor.angleR(U_RAW, true), DEC);

	Serial.print("Angle degree : ");
	Serial.println(mysensor.angleR(U_DEG, false), DEC);

	delay(2000);
}
```

### Example sketch: angle_moving_avg.ino

```cpp
/*!
    @file     angle_moving_avg.ino
    @author   SOSAndroid (E. Ha.)
    @license  BSD (see license.txt)

	read over I2C bus and averaging angle

    @section  HISTORY

    v1.0 - First release
*/
/**************************************************************************/

/**
 * @par SimStack note
 * Upstream SOSAndroid example, retained under its original BSD licence (above);
 * adapted by Simulator Solutions <john@simulatorsolutions.com.au> to the SimStack
 * AS5048B driver (class `AS5048B`, header `AS5048B.h`). The angle-unit constants
 * (U_RAW, U_DEG, ...) are supplied by AS5048B.h.
 */
#include <AS5048B.h>
#include <Wire.h>

AS5048B mysensor;

void setup() {

	//Start serial
	Serial.begin(9600);
	while (!Serial) ; //wait until Serial ready

	//Start Wire object. Unneeded here as this is done (optionnaly) by AS5048B object (see lib code - #define USE_WIREBEGIN_ENABLED)
	//Wire.begin();

	//init AS5048B object
	mysensor.begin();

	//set clock wise counting
	mysensor.setClockWise(true);

	//set the 0 to the sensorr
	//mysensor.zeroRegW(0x0);

}

void loop() {

	//prints to serial the read angle in degree and its average every 2 seconds
	//prints 2 times the exact same angle - only one measurement
	mysensor.updateMovingAvgExp();

	Serial.print("Angle degree : ");
	Serial.println(mysensor.angleR(U_DEG, false), DEC);

	Serial.print("Average ");
	Serial.println(mysensor.getMovingAvgExp(U_DEG), DEC);

	delay(2000);

}
```

---

## ByteBuffer
*From: ByteBuffer.h*

### Methods

- `void init(unsigned int buf_size)`
- `void init()`
- `void clear()`
- `void resetError()`
- `boolean checkError()`
- `void deAllocate()`
- `int getSize()`
- `int getCapacity()`
- `byte peek(unsigned int index)`
- `uint8_t putInFront(byte in)`
- `uint8_t put(byte in)`
- `uint8_t putString(char *in)`
- `void putIntInFront(int in)`
- `void putInt(int in)`
- `void putLongInFront(long in)`
- `void putLong(long in)`
- `void putFloatInFront(float in)`
- `void putFloat(float in)`
- `byte get()`
- `byte getFromBack()`
- `int getInt()`
- `int getIntFromBack()`
- `long getLong()`
- `long getLongFromBack()`
- `float getFloat()`
- `float getFloatFromBack()`

### Example sketch: PinChangeIntTest2.ino

```cpp
#define PINMODE
#define FLASH
#include <GetPSTR.h>
#include <ByteBuffer.h>
#include <PinChangeInt.h>

// This example demonstrates a configuration of 6 interrupting pins and 3 interrupt functions.
// A variety of interrupting pins have been chosen, so as to test all PORTs on the Arduino.
// The pins are as follows:
#define tPIN1 2  // port D
#define tPIN2 3
#define tPIN3 11 // Port B
#define tPIN4 12
#define tPIN5 A3 // Port C, also can be given as "17"
#define tPIN6 A4 // starts and stops the count

uint8_t pins[6]={ tPIN1, tPIN2, tPIN3, tPIN4, tPIN5, tPIN6 };
uint8_t ports[6]={ 0, 0, 0, 0, 0, 0 };

uint8_t latest_interrupted_pin;
uint8_t interrupt_count[20]={0}; // 20 possible arduino pins
uint8_t port;
uint8_t mode;

ByteBuffer printBuffer(200);
char charArray[16];
char numBuffer[5] = { 0, 0, 0, 0, 0 };
uint8_t printFull=0;

volatile boolean start=0;
volatile boolean initial=true;
long begintime=0;
long now=0;

void uint8ToHexString(char *outString, uint8_t theByte) {
  outString[0]='0'; outString[1]='x';
  uint8_t hinybble=theByte>>4;
  uint8_t lonybble=theByte & 0x0F;
  if (hinybble < 0x0a) outString[2]=hinybble+48;
  else outString[2]=hinybble+55;
  if (lonybble < 0x0a) outString[3]=lonybble+48;
  else outString[3]=lonybble+55;
  outString[4]=0;
}

void uint8ToString(char *outString, uint8_t number) {
  uint8_t hundreds=0;
  uint8_t tens=0;
  uint8_t ones=0;

  while (number >= 100 ) {
    hundreds++;
    number-=100;
  }
  while (number >= 10 ) {
    tens++;
    number-=10;
  }
  ones=number;
  ones+=48;
  if (hundreds > 0) { hundreds+=48; tens+=48; outString[0]=hundreds; outString[1]=tens; outString[2]=ones; outString[3]=0; }
  else if (tens > 0) {  tens+=48; outString[0]=tens; outString[1]=ones; outString[2]=0; }
  else { outString[0]=ones; outString[1]=0; };
}

void showMode() {
  switch (mode) {
  case FALLING:
    printBuffer.putString(getPSTR("-F-"));
  break;
  case RISING:
    printBuffer.putString(getPSTR("+R+"));
  break;
  case CHANGE:
    printBuffer.putString(getPSTR("*C*"));
  break;
  }
}

/*
void quicfunc0() {
  latest_interrupted_pin=PCintPort::arduinoPin;
  mode=PCintPort::pinmode;
  showMode();
  if (start==1) {
    interrupt_count[latest_interrupted_pin]++;
  }
  uint8ToString(numBuffer, latest_interrupted_pin);
  printBuffer.putString((char *) "f0p"); printBuffer.putString(numBuffer); printBuffer.putString((char *) "-P");
  uint8ToString(numBuffer, digitalPinToPort(latest_interrupted_pin));
  printBuffer.putString(numBuffer);
  if (start !=1) printBuffer.putString(getPSTR(" no count"));
  printBuffer.putString((char *) "\n");
};

void quicfunc1() {
  latest_interrupted_pin=PCintPort::arduinoPin;
  mode=PCintPort::pinmode;
  showMode();
  if (start==1) {
    interrupt_count[latest_interrupted_pin]++;
  }
  uint8ToString(numBuffer, latest_interrupted_pin);
  printBuffer.putString(getPSTR("f1p")); printBuffer.putString(numBuffer); printBuffer.putString((char *) "-P");
  uint8ToString(numBuffer, digitalPinToPort(latest_interrupted_pin));
  printBuffer.putString(numBuffer);
  if (start !=1) printBuffer.putString(getPSTR(" (counting off)"));
  printBuffer.putString((char *) "\n");
};
*/

void quicfunc2() {
  //*led_port|=led_mask;
  //*led_port&=not_led_mask; // 2 micros to here (ie, 2 micros used to push registers and call subroutine)
  latest_interrupted_pin=PCintPort::arduinoPin;
  mode=PCintPort::pinmode;
  showMode();
  *led_port|=led_mask; // 73 micros to get here from above.  Used in "Rigol Timing Example"
  *led_port&=not_led_mask;
  //uint8ToString(numBuffer, PCintPort::s_count); printBuffer.putString(numBuffer);
  *led_port|=led_mask; // 73 micros to get here from above.  Second pulse in "Rigol Timing Example"
  *led_port&=not_led_mask;
  printBuffer.putString(getPSTR(" f2: P"));/*
  uint8ToHexString(numBuffer, *portInputRegister(3)); printBuffer.putString(numBuffer);// C port
  printBuffer.putString(getPSTR(" pin:")); uint8ToString(numBuffer, latest_interrupted_pin); printBuffer.putString(numBuffer);
  printBuffer.putString(getPSTR(" c")); uint8ToHexString(numBuffer, PCintPort::curr); printBuffer.putString(numBuffer);
  printBuffer.putString(getPSTR(" l")); uint8ToHexString(numBuffer, PCintPort::s_lastPinView); printBuffer.putString(numBuffer);
  printBuffer.putString(getPSTR(" r")); uint8ToHexString(numBuffer, PCintPort::s_portRisingPins); printBuffer.putString(numBuffer);
  printBuffer.putString(getPSTR(" f")); uint8ToHexString(numBuffer, PCintPort::s_portFallingPins); printBuffer.putString(numBuffer);
  printBuffer.putString(getPSTR(" m")); uint8ToHexString(numBuffer, PCintPort::s_pmask); printBuffer.putString(numBuffer);
  printBuffer.putString(getPSTR(" P")); printBuffer.put(PCintPort::s_PORT); printBuffer.putString("\r\n");
  printBuffer.putString(getPSTR("cp")); uint8ToHexString(numBuffer, PCintPort::s_changedPins); printBuffer.putString(numBuffer);
  printBuffer.putString(getPSTR(" cXORlpv")); uint8ToHexString(numBuffer, PCintPort::s_currXORlastPinView); printBuffer.putString(numBuffer);
  printBuffer.putString(getPSTR(" rp_nCurr")); uint8ToHexString(numBuffer, PCintPort::s_portRisingPins_nCurr); printBuffer.putString(numBuffer);
  printBuffer.putString(getPSTR(" fp_nNCurr")); uint8ToHexString(numBuffer, PCintPort::s_portFallingPins_nNCurr); printBuffer.putString(numBuffer);
  */printBuffer.putString("\r\n");
  if (PCintPort::pcint_multi > 0) {
    printBuffer.putString("MULTI!\n"); PCintPort::pcint_multi=0;
  }
  if (PCintPort::PCIFRbug > 0) { printBuffer.putString("ERROR: BUG- PCIFR should be reset!"); PCintPort::PCIFRbug=0; }
  //s_registers, if it existed, could be used to keep a running queue of the latest interrupts that have
  //been serviced by the PCint(). But generally I don't think it's necessary for debugging at this point (famous last words?)
  /*if (PCintPort::s_count > 2) {
    for (uint8_t i=0; i < PCintPort::s_count; i++) {
      uint8ToHexString(numBuffer, PCintPort::s_registers[i]); printBuffer.putString(numBuffer); printBuffer.putString(" ");
    }
  }
  PCintPort::s_count=0;*/
  /*
  if (start == 1) {
    printBuffer.putString(getPSTR("STOP Count off\n"));
    printBuffer.putString(getPSTR("Intr OFF: (")); uint8ToString(numBuffer, tPIN1), printBuffer.putString(numBuffer);
    printBuffer.putString((char *) " "); uint8ToString(numBuffer, tPIN3), printBuffer.putString(numBuffer);
    printBuffer.putString((char *) " "); uint8ToString(numBuffer, tPIN5), printBuffer.putString(numBuffer);
    printBuffer.putString((char *) ")\n");
    PCintPort::detachInterrupt(tPIN1); PCintPort::detachInterrupt(tPIN3); PCintPort::detachInterrupt(tPIN5);
    start=0;
  } else {
    start=1;
    interrupt_count[latest_interrupted_pin]++;
    printBuffer.putString(getPSTR("START! p"));
    uint8ToString(numBuffer, latest_interrupted_pin);
    printBuffer.putString(numBuffer); printBuffer.putString((char *) "-P");
    // MIKE put the REAL PORT HERE
    uint8ToString(numBuffer, digitalPinToPort(latest_interrupted_pin));
    printBuffer.putString(numBuffer); printBuffer.putString((char *) "\n");
    if (! initial) {
      PCintPort::attachInterrupt(tPIN1, &quicfunc0, FALLING);
      PCintPort::attachInterrupt(tPIN3, &quicfunc0, CHANGE);
      PCintPort::attachInterrupt(tPIN5, &quicfunc1, CHANGE);
    } else {
      initial=false;
    }
  }*/
};

uint8_t i;
char hexBuffer[5];
void setup() {
  int8_t returncode=1;
  Serial.begin(115200);
  Serial.println("Test");
  delay(500);
  for (i=5; i < 6; i++) {
    pinMode(pins[i], INPUT); digitalWrite(pins[i], HIGH);
    ports[i]=digitalPinToPort(pins[i]);
    switch (pins[i]) {
    /*case tPIN1:
        #if PCINT_VERSION > 2100
        returncode=PCintPort::attachInterrupt(pins[i], &quicfunc0, FALLING);
        #else
        PCintPort::attachInterrupt(pins[i], &quicfunc0, FALLING);
        #endif
        Serial.println(getPSTR("FIRST FAILURE OK."));
    break;
    case tPIN3:
        #if PCINT_VERSION > 2100
        returncode=PCintPort::attachInterrupt(pins[i], &quicfunc0, CHANGE);
        #else
        PCintPort::attachInterrupt(pins[i], &quicfunc0, CHANGE);
        #endif
    break;
    case tPIN2:
    case tPIN4:
        #if PCINT_VERSION > 2100
        returncode=PCintPort::attachInterrupt(pins[i], &quicfunc0, RISING);
        #else
        PCintPort::attachInterrupt(pins[i], &quicfunc0, RISING);
        #endif
    break;
    case tPIN5:
        #if PCINT_VERSION > 2100
        returncode=PCintPort::attachInterrupt(pins[i], &quicfunc1, CHANGE);
        #else
        PCintPort::attachInterrupt(pins[i], &quicfunc1, CHANGE);
        #endif
    break;*/
    case tPIN6:
        #if PCINT_VERSION > 2100
        returncode=PCintPort::attachInterrupt(pins[i], &quicfunc2, FALLING);
        #else
        PCintPort::attachInterrupt(pins[i], &quicfunc2, FALLING);
        #endif
    break;
    }
    #if PCINT_VERSION > 2100
    Serial.print(getPSTR("setup(): Interrupt attach "));
    if (returncode != 1) Serial.print(getPSTR("unsuccessful "));
    else       Serial.print(getPSTR("GOOD "));
    Serial.print(pins[i], DEC);
    Serial.print(getPSTR(":pin, code: ")); Serial.println(returncode, DEC);
    #endif
  }
  //Serial.println(printBuffer.getCapacity(), DEC);
  //Serial.println("*---------------------------------------*");
  Serial.print("*---*");
  delay(250);
  begintime=millis();
}

void loop() {
  now=millis();
  uint8_t count;
  char outChar;
  // uint8_t bufsize;
  //if (printBuffer.getSize() != 0) { Serial.print("SZ:"); Serial.println (printBuffer.getSize(), DEC); };
  //bufsize=printBuffer.getSize();
  //if (bufsize > 0) { Serial.print("S:"); Serial.println(bufsize); }
  while ((outChar=(char)printBuffer.get()) != 0) Serial.print(outChar);
  if ((now - begintime) > 1000) {
    Serial.print(".");
    if (printBuffer.checkError()) {
      Serial.println(getPSTR("!Some output lost due to full buffer!"));
    }
    for (i=0; i < 20; i++) {
      if (interrupt_count[i] != 0) {
        count=interrupt_count[i];
        interrupt_count[i]=0;
        Serial.print(getPSTR("Count for pin "));
        if (i < 14) {
          Serial.print("D");
          Serial.print(i, DEC);
        } else {
          Serial.print("A");
          Serial.print(i-14, DEC);
        }
        Serial.print(" is ");
        Serial.println(count, DEC);
      }
    }
    begintime=millis();
  }
}
```

---

## CBMatrix
*From: CBMatrix.h*

Matrix-scanned circuit breaker input using 2 MCP23S17 chips.

> **Note:** Anti-ghosting diodes (1N4148) are required in series with each CB to prevent phantom readings when multiple CBs are closed simultaneously.
> **Note:** The column and row chips are NOT in the global Chip[] array used by PSXSwitch/PSXCB. Each CBMatrix owns its own pair of chips.  Chip addresses must not overlap with other matrices or the global chip array.  Max 4 matrices per SPI bus (addresses 0-7, 2 per matrix).
> **Note:** The column chip's INT line must be tied to ATmega D2 (shared open-drain interrupt line), same as standard SimStack input chips.

### Methods

- `void setRow(byte row, uint16_t* qCode, byte length)` — Configure a row in ROW_STRING mode (one Q code per row, PSXCB-style).
  - `row`: Row index 0 to numRows−1.
  - `qCode`: Pointer to the row's Q code variable (e.g. `&P71A).`
  - `length`: Number of active CBs in this row (1–16).
- `void setRow(byte row, uint16_t* qCodes[], byte length)` — Configure a row in INDIVIDUAL mode (one Q code per CB/column position).
  - `row`: Row index 0 to numRows−1.
  - `qCodes`: Sketch-level array of Q code pointers, one per column. Must persist for the lifetime of the CBMatrix.
  - `length`: Number of active CBs in this row (1–16, must match qCodes size).
- `void init(PSXMCP23S17* colChip, PSXMCP23S17* rowChip)` — Initialise column (input) and row (output) MCP23S17 chips.
  - `colChip`: Pointer to the column input PSXMCP23S17 instance.
  - `rowChip`: Pointer to the row output PSXMCP23S17 instance.
  - Note: Reconfigures the row chip to all-output, deactivates all rows (HIGH), and clears the column chip interrupt by reading its GPIO port.
- `*       performed inside a critical section(interrupts disabled)` — Scan the matrix and send network data for changed rows/CBs only.
  - Note: Call from loop() when the column chip interrupt fires. SPI scan is
- `void scan()` — Scan the matrix and send network data for changed rows/CBs only.
  - Note: Call from loop() when the column chip interrupt fires. SPI scan is performed inside a critical section (interrupts disabled); network sends happen outside it. AVR: SREG/cli(); STM32: PRIMASK.
- `void scanAndSendAll()` — Scan the matrix and force-send all rows/CBs (use after situation load).
  - Note: Identical scan to scan(), but every row is sent regardless of change. ROW_STRING rows are force-regenerated by feeding an inverted state first.

### Example

```cpp
#include <CBMatrix.h>

PSXMCP23S17 ColChip(0);                         // Column input chip at address 0
PSXMCP23S17 RowChip(1);                         // Row output chip at address 1
CBMatrix cbMatrix(8);                           // 8 rows of circuit breakers

void setup() {
SETUP_INIT();
cbMatrix.setRow(0, &P71A, 13);              // Row 0: P71A, 13 CBs (row-string mode)
cbMatrix.setRow(1, &P71B, 13);              // Row 1: P71B, 13 CBs
cbMatrix.setRow(2, &P71C, 13);              // Row 2: P71C, 13 CBs
cbMatrix.setRow(3, &P71D, 13);              // etc
cbMatrix.setRow(4, &P71E, 13);
cbMatrix.setRow(5, &P71F, 13);
cbMatrix.setRow(6, &P71G, 13);
cbMatrix.setRow(7, &P71H, 13);
SETUP_CB_MATRIX(cbMatrix, &ColChip, &RowChip);
SETUP_NETWORKING();
SETUP_WATCHDOG();
}

void loop() {
if (dataAvailable) {
if(loadComplete){ loadComplete=false; cbMatrix.scanAndSendAll(); }
}
CHECK_CB_MATRIX(cbMatrix);
RESET_WATCHDOG();
}
uint16_t* row0Codes[] = {&Qh100, &Qh101, &Qh102, &Qh103,   // Array of Q code pointers
&Qh104, &Qh105, &Qh106, &Qh107,    // one per column position
&Qh108, &Qh109, &Qh110, &Qh111,
&Qh112, &Qh113, &Qh114, &Qh115};

void setup() {
// ...
cbMatrix.setRow(0, row0Codes, 16);           // Individual: 16 separate Q codes
cbMatrix.setRow(1, &P71A, 13);               // Row-string: can mix modes per row
// ...
}
PSXMCP23S17 ColChip1(0), RowChip1(1);           // Matrix 1: chip addresses 0, 1
PSXMCP23S17 ColChip2(2), RowChip2(3);           // Matrix 2: chip addresses 2, 3
CBMatrix cbMatrix1(8), cbMatrix2(8);

void setup() {
// ... setRow for both matrices ...
SETUP_CB_MATRIX(cbMatrix1, &ColChip1, &RowChip1);
SETUP_CB_MATRIX(cbMatrix2, &ColChip2, &RowChip2);
}

void loop() {
if (dataAvailable) {
if(loadComplete){
loadComplete=false;
cbMatrix1.scanAndSendAll();           // Force-send all on situation load
cbMatrix2.scanAndSendAll();
}
}
CHECK_CB_MATRIX(cbMatrix1);
CHECK_CB_MATRIX(cbMatrix2);
RESET_WATCHDOG();
}
```

### Example sketch: cb_matrix.ino

```cpp
#include <SPI.h>
#include <PSXMCP23S17.h>
#include <PSXCB.h>
#include <EthernetClient.h>
#include <CBMatrix.h>

PSXMCP23S17 ColChip(0);     ///< Column input chip at MCP23S17 address 0.
PSXMCP23S17 RowChip(1);     ///< Row output chip at MCP23S17 address 1.
CBMatrix     cbMatrix(8);   ///< 8-row circuit breaker matrix.

uint16_t P71A = 710;        ///< Q code for CB row A (row 0).
uint16_t P71B = 711;        ///< Q code for CB row B (row 1).
uint16_t P71C = 712;
uint16_t P71D = 713;
uint16_t P71E = 714;
uint16_t P71F = 715;
uint16_t P71G = 716;
uint16_t P71H = 717;

void setup() {
    SETUP_INIT();
    cbMatrix.setRow(0, &P71A, 13);
    cbMatrix.setRow(1, &P71B, 13);
    cbMatrix.setRow(2, &P71C, 13);
    cbMatrix.setRow(3, &P71D, 13);
    cbMatrix.setRow(4, &P71E, 13);
    cbMatrix.setRow(5, &P71F, 13);
    cbMatrix.setRow(6, &P71G, 13);
    cbMatrix.setRow(7, &P71H, 13);
    cbMatrix.init(&ColChip, &RowChip);
    SETUP_NETWORKING();
    SETUP_WATCHDOG();
}

void loop() {
    if (dataAvailable) {
        if (loadComplete) {
            loadComplete = false;
            cbMatrix.scanAndSendAll();
        }
    }
    CHECK_CB_MATRIX(cbMatrix);
    RESET_WATCHDOG();
}
```

---

## CanbusClass
*From: Canbus.h*

### Methods

- `char init(unsigned char)`
- `char message_tx(void)`
- `char message_rx(unsigned char *buffer)`
- `char ecu_req(unsigned char pid,  char *buffer)`

---

## FirmataClass
*From: Firmata.h*

### Methods

- `void begin()` — Arduino constructors
- `void begin(long)`
- `void begin(Stream &s)`
- `void printVersion(void)` — querying functions
- `void blinkVersion(void)`
- `void printFirmwareVersion(void)`
- `void setFirmwareNameAndVersion(const char *name, byte major, byte minor)`
- `int available(void)` — serial receive handling
- `void processInput(void)`
- `void sendAnalog(byte pin, int value)` — serial send handling
- `void sendDigital(byte pin, int value)`
- `void sendDigitalPort(byte portNumber, int portData)`
- `void sendString(const char* string)`
- `void sendString(byte command, const char* string)`
- `void sendSysex(byte command, byte bytec, byte* bytev)`
- `void attach(byte command, callbackFunction newFunction)` — attach & detach callback functions to messages
- `void attach(byte command, systemResetCallbackFunction newFunction)`
- `void attach(byte command, stringCallbackFunction newFunction)`
- `void attach(byte command, sysexCallbackFunction newFunction)`
- `void detach(byte command)`

### Example sketch: OldStandardFirmata.ino

```cpp
/*
  Copyright (C) 2006-2008 Hans-Christoph Steiner.  All rights reserved.

  This library is free software; you can redistribute it and/or
  modify it under the terms of the GNU Lesser General Public
  License as published by the Free Software Foundation; either
  version 2.1 of the License, or (at your option) any later version.

  See file LICENSE.txt for further informations on licensing terms.
 */

/*
 * This is an old version of StandardFirmata (v2.0).  It is kept here because
 * its the last version that works on an ATMEGA8 chip.  Also, it can be used
 * for host software that has not been updated to a newer version of the
 * protocol.  It also uses the old baud rate of 115200 rather than 57600.
 */

#include <EEPROM.h>
#include <Firmata.h>

/*==============================================================================
 * GLOBAL VARIABLES
 *============================================================================*/

/* analog inputs */
int analogInputsToReport = 0; // bitwise array to store pin reporting
int analogPin = 0; // counter for reading analog pins

/* digital pins */
byte reportPINs[TOTAL_PORTS];   // PIN == input port
byte previousPINs[TOTAL_PORTS]; // PIN == input port
byte pinStatus[TOTAL_PINS]; // store pin status, default OUTPUT
byte portStatus[TOTAL_PORTS];

/* timer variables */
unsigned long currentMillis;     // store the current value from millis()
unsigned long previousMillis;    // for comparison with currentMillis

/*==============================================================================
 * FUNCTIONS
 *============================================================================*/

void outputPort(byte portNumber, byte portValue)
{
  portValue = portValue &~ portStatus[portNumber];
  if(previousPINs[portNumber] != portValue) {
        Firmata.sendDigitalPort(portNumber, portValue);
        previousPINs[portNumber] = portValue;
        Firmata.sendDigitalPort(portNumber, portValue);
    }
}

/* -----------------------------------------------------------------------------
 * check all the active digital inputs for change of state, then add any events
 * to the Serial output queue using Serial.print() */
void checkDigitalInputs(void)
{
    byte i, tmp;
    for(i=0; i < TOTAL_PORTS; i++) {
        if(reportPINs[i]) {
            switch(i) {
            case 0: outputPort(0, PIND &~ B00000011); break; // ignore Rx/Tx 0/1
            case 1: outputPort(1, PINB); break;
            case 2: outputPort(2, PINC); break;
            }
        }
    }
}

// -----------------------------------------------------------------------------
/* sets the pin mode to the correct state and sets the relevant bits in the
 * two bit-arrays that track Digital I/O and PWM status
 */
void setPinModeCallback(byte pin, int mode) {
    byte port = 0;
    byte offset = 0;

    if (pin < 8) {
      port = 0;
      offset = 0;
    } else if (pin < 14) {
      port = 1;
      offset = 8;
    } else if (pin < 22) {
      port = 2;
      offset = 14;
    }

    if(pin > 1) { // ignore RxTx (pins 0 and 1)
        pinStatus[pin] = mode;
        switch(mode) {
        case INPUT:
            pinMode(pin, INPUT);
            portStatus[port] = portStatus[port] &~ (1 << (pin - offset));
            break;
        case OUTPUT:
            digitalWrite(pin, LOW); // disable PWM
        case PWM:
            pinMode(pin, OUTPUT);
            portStatus[port] = portStatus[port] | (1 << (pin - offset));
            break;
        //case ANALOG: // TODO figure this out
        default:
            Firmata.sendString("");
        }
        // TODO: save status to EEPROM here, if changed
    }
}

void analogWriteCallback(byte pin, int value)
{
    setPinModeCallback(pin,PWM);
    analogWrite(pin, value);
}

void digitalWriteCallback(byte port, int value)
{
    switch(port) {
    case 0: // pins 2-7 (don't change Rx/Tx, pins 0 and 1)
        // 0xFF03 == B1111111100000011    0x03 == B00000011
        PORTD = (value &~ 0xFF03) | (PORTD & 0x03);
        break;
    case 1: // pins 8-13 (14,15 are disabled for the crystal)
        PORTB = (byte)value;
        break;
    case 2: // analog pins used as digital
        PORTC = (byte)value;
        break;
    }
}

// -----------------------------------------------------------------------------
/* sets bits in a bit array (int) to toggle the reporting of the analogIns
 */
//void FirmataClass::setAnalogPinReporting(byte pin, byte state) {
//}
void reportAnalogCallback(byte pin, int value)
{
    if(value == 0) {
        analogInputsToReport = analogInputsToReport &~ (1 << pin);
    }
    else { // everything but 0 enables reporting of that pin
        analogInputsToReport = analogInputsToReport | (1 << pin);
    }
    // TODO: save status to EEPROM here, if changed
}

void reportDigitalCallback(byte port, int value)
{
    reportPINs[port] = (byte)value;
    if(port == 2) // turn off analog reporting when used as digital
        analogInputsToReport = 0;
}

/*==============================================================================
 * SETUP()
 *============================================================================*/
void setup()
{
    byte i;

    Firmata.setFirmwareVersion(2, 0);

    Firmata.attach(ANALOG_MESSAGE, analogWriteCallback);
    Firmata.attach(DIGITAL_MESSAGE, digitalWriteCallback);
    Firmata.attach(REPORT_ANALOG, reportAnalogCallback);
    Firmata.attach(REPORT_DIGITAL, reportDigitalCallback);
    Firmata.attach(SET_PIN_MODE, setPinModeCallback);

    portStatus[0] = B00000011;  // ignore Tx/RX pins
    portStatus[1] = B11000000;  // ignore 14/15 pins
    portStatus[2] = B00000000;

//    for(i=0; i<TOTAL_PINS; ++i) { // TODO make this work with analogs
    for(i=0; i<14; ++i) {
        setPinModeCallback(i,OUTPUT);
    }
    // set all outputs to 0 to make sure internal pull-up resistors are off
    PORTB = 0; // pins 8-15
    PORTC = 0; // analog port
    PORTD = 0; // pins 0-7

    // TODO rethink the init, perhaps it should report analog on default
    for(i=0; i<TOTAL_PORTS; ++i) {
        reportPINs[i] = false;
    }
    // TODO: load state from EEPROM here

    /* send digital inputs here, if enabled, to set the initial state on the
     * host computer, since once in the loop(), this firmware will only send
     * digital data on change. */
    if(reportPINs[0]) outputPort(0, PIND &~ B00000011); // ignore Rx/Tx 0/1
    if(reportPINs[1]) outputPort(1, PINB);
    if(reportPINs[2]) outputPort(2, PINC);

    Firmata.begin(115200);
}

/*==============================================================================
 * LOOP()
 *============================================================================*/
void loop()
{
/* DIGITALREAD - as fast as possible, check for changes and output them to the
 * FTDI buffer using Serial.print()  */
    checkDigitalInputs();
    currentMillis = millis();
    if(currentMillis - previousMillis > 20) {
        previousMillis += 20;     // run this every 20ms
        /* SERIALREAD - Serial.read() uses a 128 byte circular buffer, so handle
         * all serialReads at once, i.e. empty the buffer */
        while(Firmata.available())
            Firmata.processInput();
        /* SEND FTDI WRITE BUFFER - make sure that the FTDI buffer doesn't go over
         * 60 bytes. use a timer to sending an event character every 4 ms to
         * trigger the buffer to dump. */

        /* ANALOGREAD - right after the event character, do all of the
         * analogReads().  These only need to be done every 4ms. */
        for(analogPin=0;analogPin<TOTAL_ANALOG_PINS;analogPin++) {
            if( analogInputsToReport & (1 << analogPin) ) {
                Firmata.sendAnalog(analogPin, analogRead(analogPin));
            }
        }
    }
}
```

### Example sketch: StandardFirmata.ino

```cpp
/*
  Copyright (C) 2006-2008 Hans-Christoph Steiner.  All rights reserved.
  Copyright (C) 2010-2011 Paul Stoffregen.  All rights reserved.
  Copyright (C) 2009 Shigeru Kobayashi.  All rights reserved.
  Copyright (C) 2009-2011 Jeff Hoefs.  All rights reserved.

  This library is free software; you can redistribute it and/or
  modify it under the terms of the GNU Lesser General Public
  License as published by the Free Software Foundation; either
  version 2.1 of the License, or (at your option) any later version.

  See file LICENSE.txt for further informations on licensing terms.

  formatted using the GNU C formatting and indenting
*/

/*
 * TODO: use Program Control to load stored profiles from EEPROM
 */

#include <Servo.h>
#include <Wire.h>
#include <Firmata.h>

// move the following defines to Firmata.h?
#define I2C_WRITE B00000000
#define I2C_READ B00001000
#define I2C_READ_CONTINUOUSLY B00010000
#define I2C_STOP_READING B00011000
#define I2C_READ_WRITE_MODE_MASK B00011000
#define I2C_10BIT_ADDRESS_MODE_MASK B00100000

#define MAX_QUERIES 8
#define MINIMUM_SAMPLING_INTERVAL 10

#define REGISTER_NOT_SPECIFIED -1

/*==============================================================================
 * GLOBAL VARIABLES
 *============================================================================*/

/* analog inputs */
int analogInputsToReport = 0; // bitwise array to store pin reporting

/* digital input ports */
byte reportPINs[TOTAL_PORTS];       // 1 = report this port, 0 = silence
byte previousPINs[TOTAL_PORTS];     // previous 8 bits sent

/* pins configuration */
byte pinConfig[TOTAL_PINS];         // configuration of every pin
byte portConfigInputs[TOTAL_PORTS]; // each bit: 1 = pin in INPUT, 0 = anything else
int pinState[TOTAL_PINS];           // any value that has been written

/* timer variables */
unsigned long currentMillis;        // store the current value from millis()
unsigned long previousMillis;       // for comparison with currentMillis
int samplingInterval = 19;          // how often to run the main loop (in ms)

/* i2c data */
struct i2c_device_info {
  byte addr;
  byte reg;
  byte bytes;
};

/* for i2c read continuous more */
i2c_device_info query[MAX_QUERIES];

byte i2cRxData[32];
boolean isI2CEnabled = false;
signed char queryIndex = -1;
unsigned int i2cReadDelayTime = 0;  // default delay time between i2c read request and Wire.requestFrom()

Servo servos[MAX_SERVOS];
/*==============================================================================
 * FUNCTIONS
 *============================================================================*/

void readAndReportData(byte address, int theRegister, byte numBytes) {
  // allow I2C requests that don't require a register read
  // for example, some devices using an interrupt pin to signify new data available
  // do not always require the register read so upon interrupt you call Wire.requestFrom()
  if (theRegister != REGISTER_NOT_SPECIFIED) {
    Wire.beginTransmission(address);
    #if ARDUINO >= 100
    Wire.write((byte)theRegister);
    #else
    Wire.send((byte)theRegister);
    #endif
    Wire.endTransmission();
    delayMicroseconds(i2cReadDelayTime);  // delay is necessary for some devices such as WiiNunchuck
  } else {
    theRegister = 0;  // fill the register with a dummy value
  }

  Wire.requestFrom(address, numBytes);  // all bytes are returned in requestFrom

  // check to be sure correct number of bytes were returned by slave
  if(numBytes == Wire.available()) {
    i2cRxData[0] = address;
    i2cRxData[1] = theRegister;
    for (int i = 0; i < numBytes; i++) {
      #if ARDUINO >= 100
      i2cRxData[2 + i] = Wire.read();
      #else
      i2cRxData[2 + i] = Wire.receive();
      #endif
    }
  }
  else {
    if(numBytes > Wire.available()) {
      Firmata.sendString("I2C Read Error: Too many bytes received");
    } else {
      Firmata.sendString("I2C Read Error: Too few bytes received");
    }
  }

  // send slave address, register and received bytes
  Firmata.sendSysex(SYSEX_I2C_REPLY, numBytes + 2, i2cRxData);
}

void outputPort(byte portNumber, byte portValue, byte forceSend)
{
  // pins not configured as INPUT are cleared to zeros
  portValue = portValue & portConfigInputs[portNumber];
  // only send if the value is different than previously sent
  if(forceSend || previousPINs[portNumber] != portValue) {
    Firmata.sendDigitalPort(portNumber, portValue);
    previousPINs[portNumber] = portValue;
  }
}

/* -----------------------------------------------------------------------------
 * check all the active digital inputs for change of state, then add any events
 * to the Serial output queue using Serial.print() */
void checkDigitalInputs(void)
{
  /* Using non-looping code allows constants to be given to readPort().
   * The compiler will apply substantial optimizations if the inputs
   * to readPort() are compile-time constants. */
  if (TOTAL_PORTS > 0 && reportPINs[0]) outputPort(0, readPort(0, portConfigInputs[0]), false);
  if (TOTAL_PORTS > 1 && reportPINs[1]) outputPort(1, readPort(1, portConfigInputs[1]), false);
  if (TOTAL_PORTS > 2 && reportPINs[2]) outputPort(2, readPort(2, portConfigInputs[2]), false);
  if (TOTAL_PORTS > 3 && reportPINs[3]) outputPort(3, readPort(3, portConfigInputs[3]), false);
  if (TOTAL_PORTS > 4 && reportPINs[4]) outputPort(4, readPort(4, portConfigInputs[4]), false);
  if (TOTAL_PORTS > 5 && reportPINs[5]) outputPort(5, readPort(5, portConfigInputs[5]), false);
  if (TOTAL_PORTS > 6 && reportPINs[6]) outputPort(6, readPort(6, portConfigInputs[6]), false);
  if (TOTAL_PORTS > 7 && reportPINs[7]) outputPort(7, readPort(7, portConfigInputs[7]), false);
  if (TOTAL_PORTS > 8 && reportPINs[8]) outputPort(8, readPort(8, portConfigInputs[8]), false);
  if (TOTAL_PORTS > 9 && reportPINs[9]) outputPort(9, readPort(9, portConfigInputs[9]), false);
  if (TOTAL_PORTS > 10 && reportPINs[10]) outputPort(10, readPort(10, portConfigInputs[10]), false);
  if (TOTAL_PORTS > 11 && reportPINs[11]) outputPort(11, readPort(11, portConfigInputs[11]), false);
  if (TOTAL_PORTS > 12 && reportPINs[12]) outputPort(12, readPort(12, portConfigInputs[12]), false);
  if (TOTAL_PORTS > 13 && reportPINs[13]) outputPort(13, readPort(13, portConfigInputs[13]), false);
  if (TOTAL_PORTS > 14 && reportPINs[14]) outputPort(14, readPort(14, portConfigInputs[14]), false);
  if (TOTAL_PORTS > 15 && reportPINs[15]) outputPort(15, readPort(15, portConfigInputs[15]), false);
}

// -----------------------------------------------------------------------------
/* sets the pin mode to the correct state and sets the relevant bits in the
 * two bit-arrays that track Digital I/O and PWM status
 */
void setPinModeCallback(byte pin, int mode)
{
  if (pinConfig[pin] == I2C && isI2CEnabled && mode != I2C) {
    // disable i2c so pins can be used for other functions
    // the following if statements should reconfigure the pins properly
    disableI2CPins();
  }
  if (IS_PIN_SERVO(pin) && mode != SERVO && servos[PIN_TO_SERVO(pin)].attached()) {
    servos[PIN_TO_SERVO(pin)].detach();
  }
  if (IS_PIN_ANALOG(pin)) {
    reportAnalogCallback(PIN_TO_ANALOG(pin), mode == ANALOG ? 1 : 0); // turn on/off reporting
  }
  if (IS_PIN_DIGITAL(pin)) {
    if (mode == INPUT) {
      portConfigInputs[pin/8] |= (1 << (pin & 7));
    } else {
      portConfigInputs[pin/8] &= ~(1 << (pin & 7));
    }
  }
  pinState[pin] = 0;
  switch(mode) {
  case ANALOG:
    if (IS_PIN_ANALOG(pin)) {
      if (IS_PIN_DIGITAL(pin)) {
        pinMode(PIN_TO_DIGITAL(pin), INPUT); // disable output driver
        digitalWrite(PIN_TO_DIGITAL(pin), LOW); // disable internal pull-ups
      }
      pinConfig[pin] = ANALOG;
    }
    break;
  case INPUT:
    if (IS_PIN_DIGITAL(pin)) {
      pinMode(PIN_TO_DIGITAL(pin), INPUT); // disable output driver
      digitalWrite(PIN_TO_DIGITAL(pin), LOW); // disable internal pull-ups
      pinConfig[pin] = INPUT;
    }
    break;
  case OUTPUT:
    if (IS_PIN_DIGITAL(pin)) {
      digitalWrite(PIN_TO_DIGITAL(pin), LOW); // disable PWM
      pinMode(PIN_TO_DIGITAL(pin), OUTPUT);
      pinConfig[pin] = OUTPUT;
    }
    break;
  case PWM:
    if (IS_PIN_PWM(pin)) {
      pinMode(PIN_TO_PWM(pin), OUTPUT);
      analogWrite(PIN_TO_PWM(pin), 0);
      pinConfig[pin] = PWM;
    }
    break;
  case SERVO:
    if (IS_PIN_SERVO(pin)) {
      pinConfig[pin] = SERVO;
      if (!servos[PIN_TO_SERVO(pin)].attached()) {
          servos[PIN_TO_SERVO(pin)].attach(PIN_TO_DIGITAL(pin));
      }
    }
    break;
  case I2C:
    if (IS_PIN_I2C(pin)) {
      // mark the pin as i2c
      // the user must call I2C_CONFIG to enable I2C for a device
      pinConfig[pin] = I2C;
    }
    break;
  default:
    Firmata.sendString("Unknown pin mode"); // TODO: put error msgs in EEPROM
  }
  // TODO: save status to EEPROM here, if changed
}

void analogWriteCallback(byte pin, int value)
{
  if (pin < TOTAL_PINS) {
    switch(pinConfig[pin]) {
    case SERVO:
      if (IS_PIN_SERVO(pin))
        servos[PIN_TO_SERVO(pin)].write(value);
        pinState[pin] = value;
      break;
    case PWM:
      if (IS_PIN_PWM(pin))
        analogWrite(PIN_TO_PWM(pin), value);
        pinState[pin] = value;
      break;
    }
  }
}

void digitalWriteCallback(byte port, int value)
{
  byte pin, lastPin, mask=1, pinWriteMask=0;

  if (port < TOTAL_PORTS) {
    // create a mask of the pins on this port that are writable.
    lastPin = port*8+8;
    if (lastPin > TOTAL_PINS) lastPin = TOTAL_PINS;
    for (pin=port*8; pin < lastPin; pin++) {
      // do not disturb non-digital pins (eg, Rx & Tx)
      if (IS_PIN_DIGITAL(pin)) {
        // only write to OUTPUT and INPUT (enables pullup)
        // do not touch pins in PWM, ANALOG, SERVO or other modes
        if (pinConfig[pin] == OUTPUT || pinConfig[pin] == INPUT) {
          pinWriteMask |= mask;
          pinState[pin] = ((byte)value & mask) ? 1 : 0;
        }
      }
      mask = mask << 1;
    }
    writePort(port, (byte)value, pinWriteMask);
  }
}

// -----------------------------------------------------------------------------
/* sets bits in a bit array (int) to toggle the reporting of the analogIns
 */
//void FirmataClass::setAnalogPinReporting(byte pin, byte state) {
//}
void reportAnalogCallback(byte analogPin, int value)
{
  if (analogPin < TOTAL_ANALOG_PINS) {
    if(value == 0) {
      analogInputsToReport = analogInputsToReport &~ (1 << analogPin);
    } else {
      analogInputsToReport = analogInputsToReport | (1 << analogPin);
    }
  }
  // TODO: save status to EEPROM here, if changed
}

void reportDigitalCallback(byte port, int value)
{
  if (port < TOTAL_PORTS) {
    reportPINs[port] = (byte)value;
  }
  // do not disable analog reporting on these 8 pins, to allow some
  // pins used for digital, others analog.  Instead, allow both types
  // of reporting to be enabled, but check if the pin is configured
  // as analog when sampling the analog inputs.  Likewise, while
  // scanning digital pins, portConfigInputs will mask off values from any
  // pins configured as analog
}

/*==============================================================================
 * SYSEX-BASED commands
 *============================================================================*/

void sysexCallback(byte command, byte argc, byte *argv)
{
  byte mode;
  byte slaveAddress;
  byte slaveRegister;
  byte data;
  unsigned int delayTime;

  switch(command) {
  case I2C_REQUEST:
    mode = argv[1] & I2C_READ_WRITE_MODE_MASK;
    if (argv[1] & I2C_10BIT_ADDRESS_MODE_MASK) {
      Firmata.sendString("10-bit addressing mode is not yet supported");
      return;
    }
    else {
      slaveAddress = argv[0];
    }

    switch(mode) {
    case I2C_WRITE:
      Wire.beginTransmission(slaveAddress);
      for (byte i = 2; i < argc; i += 2) {
        data = argv[i] + (argv[i + 1] << 7);
        #if ARDUINO >= 100
        Wire.write(data);
        #else
        Wire.send(data);
        #endif
      }
      Wire.endTransmission();
      delayMicroseconds(70);
      break;
    case I2C_READ:
      if (argc == 6) {
        // a slave register is specified
        slaveRegister = argv[2] + (argv[3] << 7);
        data = argv[4] + (argv[5] << 7);  // bytes to read
        readAndReportData(slaveAddress, (int)slaveRegister, data);
      }
      else {
        // a slave register is NOT specified
        data = argv[2] + (argv[3] << 7);  // bytes to read
        readAndReportData(slaveAddress, (int)REGISTER_NOT_SPECIFIED, data);
      }
      break;
    case I2C_READ_CONTINUOUSLY:
      if ((queryIndex + 1) >= MAX_QUERIES) {
        // too many queries, just ignore
        Firmata.sendString("too many queries");
        break;
      }
      queryIndex++;
      query[queryIndex].addr = slaveAddress;
      query[queryIndex].reg = argv[2] + (argv[3] << 7);
      query[queryIndex].bytes = argv[4] + (argv[5] << 7);
      break;
    case I2C_STOP_READING:
	  byte queryIndexToSkip;
      // if read continuous mode is enabled for only 1 i2c device, disable
      // read continuous reporting for that device
      if (queryIndex <= 0) {
        queryIndex = -1;
      } else {
        // if read continuous mode is enabled for multiple devices,
        // determine which device to stop reading and remove it's data from
        // the array, shifiting other array data to fill the space
        for (byte i = 0; i < queryIndex + 1; i++) {
          if (query[i].addr = slaveAddress) {
            queryIndexToSkip = i;
            break;
          }
        }

        for (byte i = queryIndexToSkip; i<queryIndex + 1; i++) {
          if (i < MAX_QUERIES) {
            query[i].addr = query[i+1].addr;
            query[i].reg = query[i+1].addr;
            query[i].bytes = query[i+1].bytes;
          }
        }
        queryIndex--;
      }
      break;
    default:
      break;
    }
    break;
  case I2C_CONFIG:
    delayTime = (argv[0] + (argv[1] << 7));

    if(delayTime > 0) {
      i2cReadDelayTime = delayTime;
    }

    if (!isI2CEnabled) {
      enableI2CPins();
    }

    break;
  case SERVO_CONFIG:
    if(argc > 4) {
      // these vars are here for clarity, they'll optimized away by the compiler
      byte pin = argv[0];
      int minPulse = argv[1] + (argv[2] << 7);
      int maxPulse = argv[3] + (argv[4] << 7);

      if (IS_PIN_SERVO(pin)) {
        if (servos[PIN_TO_SERVO(pin)].attached())
          servos[PIN_TO_SERVO(pin)].detach();
        servos[PIN_TO_SERVO(pin)].attach(PIN_TO_DIGITAL(pin), minPulse, maxPulse);
        setPinModeCallback(pin, SERVO);
      }
    }
    break;
  case SAMPLING_INTERVAL:
    if (argc > 1) {
      samplingInterval = argv[0] + (argv[1] << 7);
      if (samplingInterval < MINIMUM_SAMPLING_INTERVAL) {
        samplingInterval = MINIMUM_SAMPLING_INTERVAL;
      }
    } else {
      //Firmata.sendString("Not enough data");
    }
    break;
  case EXTENDED_ANALOG:
    if (argc > 1) {
      int val = argv[1];
      if (argc > 2) val |= (argv[2] << 7);
      if (argc > 3) val |= (argv[3] << 14);
      analogWriteCallback(argv[0], val);
    }
    break;
  case CAPABILITY_QUERY:
    Serial.write(START_SYSEX);
    Serial.write(CAPABILITY_RESPONSE);
    for (byte pin=0; pin < TOTAL_PINS; pin++) {
      if (IS_PIN_DIGITAL(pin)) {
        Serial.write((byte)INPUT);
        Serial.write(1);
        Serial.write((byte)OUTPUT);
        Serial.write(1);
      }
      if (IS_PIN_ANALOG(pin)) {
        Serial.write(ANALOG);
        Serial.write(10);
      }
      if (IS_PIN_PWM(pin)) {
        Serial.write(PWM);
        Serial.write(8);
      }
      if (IS_PIN_SERVO(pin)) {
        Serial.write(SERVO);
        Serial.write(14);
      }
      if (IS_PIN_I2C(pin)) {
        Serial.write(I2C);
        Serial.write(1);  // to do: determine appropriate value
      }
      Serial.write(127);
    }
    Serial.write(END_SYSEX);
    break;
  case PIN_STATE_QUERY:
    if (argc > 0) {
      byte pin=argv[0];
      Serial.write(START_SYSEX);
      Serial.write(PIN_STATE_RESPONSE);
      Serial.write(pin);
      if (pin < TOTAL_PINS) {
        Serial.write((byte)pinConfig[pin]);
	Serial.write((byte)pinState[pin] & 0x7F);
	if (pinState[pin] & 0xFF80) Serial.write((byte)(pinState[pin] >> 7) & 0x7F);
	if (pinState[pin] & 0xC000) Serial.write((byte)(pinState[pin] >> 14) & 0x7F);
      }
      Serial.write(END_SYSEX);
    }
    break;
  case ANALOG_MAPPING_QUERY:
    Serial.write(START_SYSEX);
    Serial.write(ANALOG_MAPPING_RESPONSE);
    for (byte pin=0; pin < TOTAL_PINS; pin++) {
      Serial.write(IS_PIN_ANALOG(pin) ? PIN_TO_ANALOG(pin) : 127);
    }
    Serial.write(END_SYSEX);
    break;
  }
}

void enableI2CPins()
{
  byte i;
  // is there a faster way to do this? would probaby require importing
  // Arduino.h to get SCL and SDA pins
  for (i=0; i < TOTAL_PINS; i++) {
    if(IS_PIN_I2C(i)) {
      // mark pins as i2c so they are ignore in non i2c data requests
      setPinModeCallback(i, I2C);
    }
  }

  isI2CEnabled = true;

  // is there enough time before the first I2C request to call this here?
  Wire.begin();
}

/* disable the i2c pins so they can be used for other functions */
void disableI2CPins() {
    isI2CEnabled = false;
    // disable read continuous mode for all devices
    queryIndex = -1;
    // uncomment the following if or when the end() method is added to Wire library
    // Wire.end();
}

/*==============================================================================
 * SETUP()
 *============================================================================*/

void systemResetCallback()
{
  // initialize a defalt state
  // TODO: option to load config from EEPROM instead of default
  if (isI2CEnabled) {
  	disableI2CPins();
  }
  for (byte i=0; i < TOTAL_PORTS; i++) {
    reportPINs[i] = false;      // by default, reporting off
    portConfigInputs[i] = 0;	// until activated
    previousPINs[i] = 0;
  }
  // pins with analog capability default to analog input
  // otherwise, pins default to digital output
  for (byte i=0; i < TOTAL_PINS; i++) {
    if (IS_PIN_ANALOG(i)) {
      // turns off pullup, configures everything
      setPinModeCallback(i, ANALOG);
    } else {
      // sets the output to 0, configures portConfigInputs
      setPinModeCallback(i, OUTPUT);
    }
  }
  // by default, do not report any analog inputs
  analogInputsToReport = 0;

  /* send digital inputs to set the initial state on the host computer,
   * since once in the loop(), this firmware will only send on change */
  /*
  TODO: this can never execute, since no pins default to digital input
        but it will be needed when/if we support EEPROM stored config
  for (byte i=0; i < TOTAL_PORTS; i++) {
    outputPort(i, readPort(i, portConfigInputs[i]), true);
  }
  */
}

void setup()
{
  Firmata.setFirmwareVersion(FIRMATA_MAJOR_VERSION, FIRMATA_MINOR_VERSION);

  Firmata.attach(ANALOG_MESSAGE, analogWriteCallback);
  Firmata.attach(DIGITAL_MESSAGE, digitalWriteCallback);
  Firmata.attach(REPORT_ANALOG, reportAnalogCallback);
  Firmata.attach(REPORT_DIGITAL, reportDigitalCallback);
  Firmata.attach(SET_PIN_MODE, setPinModeCallback);
  Firmata.attach(START_SYSEX, sysexCallback);
  Firmata.attach(SYSTEM_RESET, systemResetCallback);

  Firmata.begin(57600);
  systemResetCallback();  // reset to default config
}

/*==============================================================================
 * LOOP()
 *============================================================================*/
void loop()
{
  byte pin, analogPin;

  /* DIGITALREAD - as fast as possible, check for changes and output them to the
   * FTDI buffer using Serial.print()  */
  checkDigitalInputs();

  /* SERIALREAD - processing incoming messagse as soon as possible, while still
   * checking digital inputs.  */
  while(Firmata.available())
    Firmata.processInput();

  /* SEND FTDI WRITE BUFFER - make sure that the FTDI buffer doesn't go over
   * 60 bytes. use a timer to sending an event character every 4
// ... (truncated)
```

---

## FirmataClass
*From: Firmata.h*

### Methods

- `void begin()` — Arduino constructors
- `void begin(long)`
- `void begin(Stream &s)`
- `void printVersion(void)` — querying functions
- `void blinkVersion(void)`
- `void printFirmwareVersion(void)`
- `void setFirmwareNameAndVersion(const char *name, byte major, byte minor)`
- `int available(void)` — serial receive handling
- `void processInput(void)`
- `void sendAnalog(byte pin, int value)` — serial send handling
- `void sendDigital(byte pin, int value)`
- `void sendDigitalPort(byte portNumber, int portData)`
- `void sendString(const char* string)`
- `void sendString(byte command, const char* string)`
- `void sendSysex(byte command, byte bytec, byte* bytev)`
- `void write(byte c)`
- `void attach(byte command, callbackFunction newFunction)` — attach & detach callback functions to messages
- `void attach(byte command, systemResetCallbackFunction newFunction)`
- `void attach(byte command, stringCallbackFunction newFunction)`
- `void attach(byte command, sysexCallbackFunction newFunction)`
- `void detach(byte command)`

### Example sketch: OldStandardFirmata.ino

```cpp
/*
  Copyright (C) 2006-2008 Hans-Christoph Steiner.  All rights reserved.

  This library is free software; you can redistribute it and/or
  modify it under the terms of the GNU Lesser General Public
  License as published by the Free Software Foundation; either
  version 2.1 of the License, or (at your option) any later version.

  See file LICENSE.txt for further informations on licensing terms.
 */

/*
 * This is an old version of StandardFirmata (v2.0).  It is kept here because
 * its the last version that works on an ATMEGA8 chip.  Also, it can be used
 * for host software that has not been updated to a newer version of the
 * protocol.  It also uses the old baud rate of 115200 rather than 57600.
 */

#include <EEPROM.h>
#include <Firmata.h>

/*==============================================================================
 * GLOBAL VARIABLES
 *============================================================================*/

/* analog inputs */
int analogInputsToReport = 0; // bitwise array to store pin reporting
int analogPin = 0; // counter for reading analog pins

/* digital pins */
byte reportPINs[TOTAL_PORTS];   // PIN == input port
byte previousPINs[TOTAL_PORTS]; // PIN == input port
byte pinStatus[TOTAL_PINS]; // store pin status, default OUTPUT
byte portStatus[TOTAL_PORTS];

/* timer variables */
unsigned long currentMillis;     // store the current value from millis()
unsigned long previousMillis;    // for comparison with currentMillis

/*==============================================================================
 * FUNCTIONS
 *============================================================================*/

void outputPort(byte portNumber, byte portValue)
{
  portValue = portValue &~ portStatus[portNumber];
  if(previousPINs[portNumber] != portValue) {
        Firmata.sendDigitalPort(portNumber, portValue);
        previousPINs[portNumber] = portValue;
        Firmata.sendDigitalPort(portNumber, portValue);
    }
}

/* -----------------------------------------------------------------------------
 * check all the active digital inputs for change of state, then add any events
 * to the Serial output queue using Serial.print() */
void checkDigitalInputs(void)
{
    byte i, tmp;
    for(i=0; i < TOTAL_PORTS; i++) {
        if(reportPINs[i]) {
            switch(i) {
            case 0: outputPort(0, PIND &~ B00000011); break; // ignore Rx/Tx 0/1
            case 1: outputPort(1, PINB); break;
            case 2: outputPort(2, PINC); break;
            }
        }
    }
}

// -----------------------------------------------------------------------------
/* sets the pin mode to the correct state and sets the relevant bits in the
 * two bit-arrays that track Digital I/O and PWM status
 */
void setPinModeCallback(byte pin, int mode) {
    byte port = 0;
    byte offset = 0;

    if (pin < 8) {
      port = 0;
      offset = 0;
    } else if (pin < 14) {
      port = 1;
      offset = 8;
    } else if (pin < 22) {
      port = 2;
      offset = 14;
    }

    if(pin > 1) { // ignore RxTx (pins 0 and 1)
        pinStatus[pin] = mode;
        switch(mode) {
        case INPUT:
            pinMode(pin, INPUT);
            portStatus[port] = portStatus[port] &~ (1 << (pin - offset));
            break;
        case OUTPUT:
            digitalWrite(pin, LOW); // disable PWM
        case PWM:
            pinMode(pin, OUTPUT);
            portStatus[port] = portStatus[port] | (1 << (pin - offset));
            break;
        //case ANALOG: // TODO figure this out
        default:
            Firmata.sendString("");
        }
        // TODO: save status to EEPROM here, if changed
    }
}

void analogWriteCallback(byte pin, int value)
{
    setPinModeCallback(pin,PWM);
    analogWrite(pin, value);
}

void digitalWriteCallback(byte port, int value)
{
    switch(port) {
    case 0: // pins 2-7 (don't change Rx/Tx, pins 0 and 1)
        // 0xFF03 == B1111111100000011    0x03 == B00000011
        PORTD = (value &~ 0xFF03) | (PORTD & 0x03);
        break;
    case 1: // pins 8-13 (14,15 are disabled for the crystal)
        PORTB = (byte)value;
        break;
    case 2: // analog pins used as digital
        PORTC = (byte)value;
        break;
    }
}

// -----------------------------------------------------------------------------
/* sets bits in a bit array (int) to toggle the reporting of the analogIns
 */
//void FirmataClass::setAnalogPinReporting(byte pin, byte state) {
//}
void reportAnalogCallback(byte pin, int value)
{
    if(value == 0) {
        analogInputsToReport = analogInputsToReport &~ (1 << pin);
    }
    else { // everything but 0 enables reporting of that pin
        analogInputsToReport = analogInputsToReport | (1 << pin);
    }
    // TODO: save status to EEPROM here, if changed
}

void reportDigitalCallback(byte port, int value)
{
    reportPINs[port] = (byte)value;
    if(port == 2) // turn off analog reporting when used as digital
        analogInputsToReport = 0;
}

/*==============================================================================
 * SETUP()
 *============================================================================*/
void setup()
{
    byte i;

    Firmata.setFirmwareVersion(2, 0);

    Firmata.attach(ANALOG_MESSAGE, analogWriteCallback);
    Firmata.attach(DIGITAL_MESSAGE, digitalWriteCallback);
    Firmata.attach(REPORT_ANALOG, reportAnalogCallback);
    Firmata.attach(REPORT_DIGITAL, reportDigitalCallback);
    Firmata.attach(SET_PIN_MODE, setPinModeCallback);

    portStatus[0] = B00000011;  // ignore Tx/RX pins
    portStatus[1] = B11000000;  // ignore 14/15 pins
    portStatus[2] = B00000000;

//    for(i=0; i<TOTAL_PINS; ++i) { // TODO make this work with analogs
    for(i=0; i<14; ++i) {
        setPinModeCallback(i,OUTPUT);
    }
    // set all outputs to 0 to make sure internal pull-up resistors are off
    PORTB = 0; // pins 8-15
    PORTC = 0; // analog port
    PORTD = 0; // pins 0-7

    // TODO rethink the init, perhaps it should report analog on default
    for(i=0; i<TOTAL_PORTS; ++i) {
        reportPINs[i] = false;
    }
    // TODO: load state from EEPROM here

    /* send digital inputs here, if enabled, to set the initial state on the
     * host computer, since once in the loop(), this firmware will only send
     * digital data on change. */
    if(reportPINs[0]) outputPort(0, PIND &~ B00000011); // ignore Rx/Tx 0/1
    if(reportPINs[1]) outputPort(1, PINB);
    if(reportPINs[2]) outputPort(2, PINC);

    Firmata.begin(115200);
}

/*==============================================================================
 * LOOP()
 *============================================================================*/
void loop()
{
/* DIGITALREAD - as fast as possible, check for changes and output them to the
 * FTDI buffer using Serial.print()  */
    checkDigitalInputs();
    currentMillis = millis();
    if(currentMillis - previousMillis > 20) {
        previousMillis += 20;     // run this every 20ms
        /* SERIALREAD - Serial.read() uses a 128 byte circular buffer, so handle
         * all serialReads at once, i.e. empty the buffer */
        while(Firmata.available())
            Firmata.processInput();
        /* SEND FTDI WRITE BUFFER - make sure that the FTDI buffer doesn't go over
         * 60 bytes. use a timer to sending an event character every 4 ms to
         * trigger the buffer to dump. */

        /* ANALOGREAD - right after the event character, do all of the
         * analogReads().  These only need to be done every 4ms. */
        for(analogPin=0;analogPin<TOTAL_ANALOG_PINS;analogPin++) {
            if( analogInputsToReport & (1 << analogPin) ) {
                Firmata.sendAnalog(analogPin, analogRead(analogPin));
            }
        }
    }
}
```

### Example sketch: StandardFirmata.ino

```cpp
/*
  Copyright (C) 2006-2008 Hans-Christoph Steiner.  All rights reserved.
  Copyright (C) 2010-2011 Paul Stoffregen.  All rights reserved.
  Copyright (C) 2009 Shigeru Kobayashi.  All rights reserved.
  Copyright (C) 2009-2011 Jeff Hoefs.  All rights reserved.

  This library is free software; you can redistribute it and/or
  modify it under the terms of the GNU Lesser General Public
  License as published by the Free Software Foundation; either
  version 2.1 of the License, or (at your option) any later version.

  See file LICENSE.txt for further informations on licensing terms.

  formatted using the GNU C formatting and indenting
*/

/*
 * TODO: use Program Control to load stored profiles from EEPROM
 */

#include <Servo.h>
#include <Wire.h>
#include <Firmata.h>

// move the following defines to Firmata.h?
#define I2C_WRITE B00000000
#define I2C_READ B00001000
#define I2C_READ_CONTINUOUSLY B00010000
#define I2C_STOP_READING B00011000
#define I2C_READ_WRITE_MODE_MASK B00011000
#define I2C_10BIT_ADDRESS_MODE_MASK B00100000

#define MAX_QUERIES 8
#define MINIMUM_SAMPLING_INTERVAL 10

#define REGISTER_NOT_SPECIFIED -1

/*==============================================================================
 * GLOBAL VARIABLES
 *============================================================================*/

/* analog inputs */
int analogInputsToReport = 0; // bitwise array to store pin reporting

/* digital input ports */
byte reportPINs[TOTAL_PORTS];       // 1 = report this port, 0 = silence
byte previousPINs[TOTAL_PORTS];     // previous 8 bits sent

/* pins configuration */
byte pinConfig[TOTAL_PINS];         // configuration of every pin
byte portConfigInputs[TOTAL_PORTS]; // each bit: 1 = pin in INPUT, 0 = anything else
int pinState[TOTAL_PINS];           // any value that has been written

/* timer variables */
unsigned long currentMillis;        // store the current value from millis()
unsigned long previousMillis;       // for comparison with currentMillis
int samplingInterval = 19;          // how often to run the main loop (in ms)

/* i2c data */
struct i2c_device_info {
  byte addr;
  byte reg;
  byte bytes;
};

/* for i2c read continuous more */
i2c_device_info query[MAX_QUERIES];

byte i2cRxData[32];
boolean isI2CEnabled = false;
signed char queryIndex = -1;
unsigned int i2cReadDelayTime = 0;  // default delay time between i2c read request and Wire.requestFrom()

Servo servos[MAX_SERVOS];
/*==============================================================================
 * FUNCTIONS
 *============================================================================*/

void readAndReportData(byte address, int theRegister, byte numBytes) {
  // allow I2C requests that don't require a register read
  // for example, some devices using an interrupt pin to signify new data available
  // do not always require the register read so upon interrupt you call Wire.requestFrom()
  if (theRegister != REGISTER_NOT_SPECIFIED) {
    Wire.beginTransmission(address);
    #if ARDUINO >= 100
    Wire.write((byte)theRegister);
    #else
    Wire.send((byte)theRegister);
    #endif
    Wire.endTransmission();
    delayMicroseconds(i2cReadDelayTime);  // delay is necessary for some devices such as WiiNunchuck
  } else {
    theRegister = 0;  // fill the register with a dummy value
  }

  Wire.requestFrom(address, numBytes);  // all bytes are returned in requestFrom

  // check to be sure correct number of bytes were returned by slave
  if(numBytes == Wire.available()) {
    i2cRxData[0] = address;
    i2cRxData[1] = theRegister;
    for (int i = 0; i < numBytes; i++) {
      #if ARDUINO >= 100
      i2cRxData[2 + i] = Wire.read();
      #else
      i2cRxData[2 + i] = Wire.receive();
      #endif
    }
  }
  else {
    if(numBytes > Wire.available()) {
      Firmata.sendString("I2C Read Error: Too many bytes received");
    } else {
      Firmata.sendString("I2C Read Error: Too few bytes received");
    }
  }

  // send slave address, register and received bytes
  Firmata.sendSysex(SYSEX_I2C_REPLY, numBytes + 2, i2cRxData);
}

void outputPort(byte portNumber, byte portValue, byte forceSend)
{
  // pins not configured as INPUT are cleared to zeros
  portValue = portValue & portConfigInputs[portNumber];
  // only send if the value is different than previously sent
  if(forceSend || previousPINs[portNumber] != portValue) {
    Firmata.sendDigitalPort(portNumber, portValue);
    previousPINs[portNumber] = portValue;
  }
}

/* -----------------------------------------------------------------------------
 * check all the active digital inputs for change of state, then add any events
 * to the Serial output queue using Serial.print() */
void checkDigitalInputs(void)
{
  /* Using non-looping code allows constants to be given to readPort().
   * The compiler will apply substantial optimizations if the inputs
   * to readPort() are compile-time constants. */
  if (TOTAL_PORTS > 0 && reportPINs[0]) outputPort(0, readPort(0, portConfigInputs[0]), false);
  if (TOTAL_PORTS > 1 && reportPINs[1]) outputPort(1, readPort(1, portConfigInputs[1]), false);
  if (TOTAL_PORTS > 2 && reportPINs[2]) outputPort(2, readPort(2, portConfigInputs[2]), false);
  if (TOTAL_PORTS > 3 && reportPINs[3]) outputPort(3, readPort(3, portConfigInputs[3]), false);
  if (TOTAL_PORTS > 4 && reportPINs[4]) outputPort(4, readPort(4, portConfigInputs[4]), false);
  if (TOTAL_PORTS > 5 && reportPINs[5]) outputPort(5, readPort(5, portConfigInputs[5]), false);
  if (TOTAL_PORTS > 6 && reportPINs[6]) outputPort(6, readPort(6, portConfigInputs[6]), false);
  if (TOTAL_PORTS > 7 && reportPINs[7]) outputPort(7, readPort(7, portConfigInputs[7]), false);
  if (TOTAL_PORTS > 8 && reportPINs[8]) outputPort(8, readPort(8, portConfigInputs[8]), false);
  if (TOTAL_PORTS > 9 && reportPINs[9]) outputPort(9, readPort(9, portConfigInputs[9]), false);
  if (TOTAL_PORTS > 10 && reportPINs[10]) outputPort(10, readPort(10, portConfigInputs[10]), false);
  if (TOTAL_PORTS > 11 && reportPINs[11]) outputPort(11, readPort(11, portConfigInputs[11]), false);
  if (TOTAL_PORTS > 12 && reportPINs[12]) outputPort(12, readPort(12, portConfigInputs[12]), false);
  if (TOTAL_PORTS > 13 && reportPINs[13]) outputPort(13, readPort(13, portConfigInputs[13]), false);
  if (TOTAL_PORTS > 14 && reportPINs[14]) outputPort(14, readPort(14, portConfigInputs[14]), false);
  if (TOTAL_PORTS > 15 && reportPINs[15]) outputPort(15, readPort(15, portConfigInputs[15]), false);
}

// -----------------------------------------------------------------------------
/* sets the pin mode to the correct state and sets the relevant bits in the
 * two bit-arrays that track Digital I/O and PWM status
 */
void setPinModeCallback(byte pin, int mode)
{
  if (pinConfig[pin] == I2C && isI2CEnabled && mode != I2C) {
    // disable i2c so pins can be used for other functions
    // the following if statements should reconfigure the pins properly
    disableI2CPins();
  }
  if (IS_PIN_SERVO(pin) && mode != SERVO && servos[PIN_TO_SERVO(pin)].attached()) {
    servos[PIN_TO_SERVO(pin)].detach();
  }
  if (IS_PIN_ANALOG(pin)) {
    reportAnalogCallback(PIN_TO_ANALOG(pin), mode == ANALOG ? 1 : 0); // turn on/off reporting
  }
  if (IS_PIN_DIGITAL(pin)) {
    if (mode == INPUT) {
      portConfigInputs[pin/8] |= (1 << (pin & 7));
    } else {
      portConfigInputs[pin/8] &= ~(1 << (pin & 7));
    }
  }
  pinState[pin] = 0;
  switch(mode) {
  case ANALOG:
    if (IS_PIN_ANALOG(pin)) {
      if (IS_PIN_DIGITAL(pin)) {
        pinMode(PIN_TO_DIGITAL(pin), INPUT); // disable output driver
        digitalWrite(PIN_TO_DIGITAL(pin), LOW); // disable internal pull-ups
      }
      pinConfig[pin] = ANALOG;
    }
    break;
  case INPUT:
    if (IS_PIN_DIGITAL(pin)) {
      pinMode(PIN_TO_DIGITAL(pin), INPUT); // disable output driver
      digitalWrite(PIN_TO_DIGITAL(pin), LOW); // disable internal pull-ups
      pinConfig[pin] = INPUT;
    }
    break;
  case OUTPUT:
    if (IS_PIN_DIGITAL(pin)) {
      digitalWrite(PIN_TO_DIGITAL(pin), LOW); // disable PWM
      pinMode(PIN_TO_DIGITAL(pin), OUTPUT);
      pinConfig[pin] = OUTPUT;
    }
    break;
  case PWM:
    if (IS_PIN_PWM(pin)) {
      pinMode(PIN_TO_PWM(pin), OUTPUT);
      analogWrite(PIN_TO_PWM(pin), 0);
      pinConfig[pin] = PWM;
    }
    break;
  case SERVO:
    if (IS_PIN_SERVO(pin)) {
      pinConfig[pin] = SERVO;
      if (!servos[PIN_TO_SERVO(pin)].attached()) {
          servos[PIN_TO_SERVO(pin)].attach(PIN_TO_DIGITAL(pin));
      }
    }
    break;
  case I2C:
    if (IS_PIN_I2C(pin)) {
      // mark the pin as i2c
      // the user must call I2C_CONFIG to enable I2C for a device
      pinConfig[pin] = I2C;
    }
    break;
  default:
    Firmata.sendString("Unknown pin mode"); // TODO: put error msgs in EEPROM
  }
  // TODO: save status to EEPROM here, if changed
}

void analogWriteCallback(byte pin, int value)
{
  if (pin < TOTAL_PINS) {
    switch(pinConfig[pin]) {
    case SERVO:
      if (IS_PIN_SERVO(pin))
        servos[PIN_TO_SERVO(pin)].write(value);
        pinState[pin] = value;
      break;
    case PWM:
      if (IS_PIN_PWM(pin))
        analogWrite(PIN_TO_PWM(pin), value);
        pinState[pin] = value;
      break;
    }
  }
}

void digitalWriteCallback(byte port, int value)
{
  byte pin, lastPin, mask=1, pinWriteMask=0;

  if (port < TOTAL_PORTS) {
    // create a mask of the pins on this port that are writable.
    lastPin = port*8+8;
    if (lastPin > TOTAL_PINS) lastPin = TOTAL_PINS;
    for (pin=port*8; pin < lastPin; pin++) {
      // do not disturb non-digital pins (eg, Rx & Tx)
      if (IS_PIN_DIGITAL(pin)) {
        // only write to OUTPUT and INPUT (enables pullup)
        // do not touch pins in PWM, ANALOG, SERVO or other modes
        if (pinConfig[pin] == OUTPUT || pinConfig[pin] == INPUT) {
          pinWriteMask |= mask;
          pinState[pin] = ((byte)value & mask) ? 1 : 0;
        }
      }
      mask = mask << 1;
    }
    writePort(port, (byte)value, pinWriteMask);
  }
}

// -----------------------------------------------------------------------------
/* sets bits in a bit array (int) to toggle the reporting of the analogIns
 */
//void FirmataClass::setAnalogPinReporting(byte pin, byte state) {
//}
void reportAnalogCallback(byte analogPin, int value)
{
  if (analogPin < TOTAL_ANALOG_PINS) {
    if(value == 0) {
      analogInputsToReport = analogInputsToReport &~ (1 << analogPin);
    } else {
      analogInputsToReport = analogInputsToReport | (1 << analogPin);
    }
  }
  // TODO: save status to EEPROM here, if changed
}

void reportDigitalCallback(byte port, int value)
{
  if (port < TOTAL_PORTS) {
    reportPINs[port] = (byte)value;
  }
  // do not disable analog reporting on these 8 pins, to allow some
  // pins used for digital, others analog.  Instead, allow both types
  // of reporting to be enabled, but check if the pin is configured
  // as analog when sampling the analog inputs.  Likewise, while
  // scanning digital pins, portConfigInputs will mask off values from any
  // pins configured as analog
}

/*==============================================================================
 * SYSEX-BASED commands
 *============================================================================*/

void sysexCallback(byte command, byte argc, byte *argv)
{
  byte mode;
  byte slaveAddress;
  byte slaveRegister;
  byte data;
  unsigned int delayTime;

  switch(command) {
  case I2C_REQUEST:
    mode = argv[1] & I2C_READ_WRITE_MODE_MASK;
    if (argv[1] & I2C_10BIT_ADDRESS_MODE_MASK) {
      Firmata.sendString("10-bit addressing mode is not yet supported");
      return;
    }
    else {
      slaveAddress = argv[0];
    }

    switch(mode) {
    case I2C_WRITE:
      Wire.beginTransmission(slaveAddress);
      for (byte i = 2; i < argc; i += 2) {
        data = argv[i] + (argv[i + 1] << 7);
        #if ARDUINO >= 100
        Wire.write(data);
        #else
        Wire.send(data);
        #endif
      }
      Wire.endTransmission();
      delayMicroseconds(70);
      break;
    case I2C_READ:
      if (argc == 6) {
        // a slave register is specified
        slaveRegister = argv[2] + (argv[3] << 7);
        data = argv[4] + (argv[5] << 7);  // bytes to read
        readAndReportData(slaveAddress, (int)slaveRegister, data);
      }
      else {
        // a slave register is NOT specified
        data = argv[2] + (argv[3] << 7);  // bytes to read
        readAndReportData(slaveAddress, (int)REGISTER_NOT_SPECIFIED, data);
      }
      break;
    case I2C_READ_CONTINUOUSLY:
      if ((queryIndex + 1) >= MAX_QUERIES) {
        // too many queries, just ignore
        Firmata.sendString("too many queries");
        break;
      }
      queryIndex++;
      query[queryIndex].addr = slaveAddress;
      query[queryIndex].reg = argv[2] + (argv[3] << 7);
      query[queryIndex].bytes = argv[4] + (argv[5] << 7);
      break;
    case I2C_STOP_READING:
	  byte queryIndexToSkip;
      // if read continuous mode is enabled for only 1 i2c device, disable
      // read continuous reporting for that device
      if (queryIndex <= 0) {
        queryIndex = -1;
      } else {
        // if read continuous mode is enabled for multiple devices,
        // determine which device to stop reading and remove it's data from
        // the array, shifiting other array data to fill the space
        for (byte i = 0; i < queryIndex + 1; i++) {
          if (query[i].addr = slaveAddress) {
            queryIndexToSkip = i;
            break;
          }
        }

        for (byte i = queryIndexToSkip; i<queryIndex + 1; i++) {
          if (i < MAX_QUERIES) {
            query[i].addr = query[i+1].addr;
            query[i].reg = query[i+1].addr;
            query[i].bytes = query[i+1].bytes;
          }
        }
        queryIndex--;
      }
      break;
    default:
      break;
    }
    break;
  case I2C_CONFIG:
    delayTime = (argv[0] + (argv[1] << 7));

    if(delayTime > 0) {
      i2cReadDelayTime = delayTime;
    }

    if (!isI2CEnabled) {
      enableI2CPins();
    }

    break;
  case SERVO_CONFIG:
    if(argc > 4) {
      // these vars are here for clarity, they'll optimized away by the compiler
      byte pin = argv[0];
      int minPulse = argv[1] + (argv[2] << 7);
      int maxPulse = argv[3] + (argv[4] << 7);

      if (IS_PIN_SERVO(pin)) {
        if (servos[PIN_TO_SERVO(pin)].attached())
          servos[PIN_TO_SERVO(pin)].detach();
        servos[PIN_TO_SERVO(pin)].attach(PIN_TO_DIGITAL(pin), minPulse, maxPulse);
        setPinModeCallback(pin, SERVO);
      }
    }
    break;
  case SAMPLING_INTERVAL:
    if (argc > 1) {
      samplingInterval = argv[0] + (argv[1] << 7);
      if (samplingInterval < MINIMUM_SAMPLING_INTERVAL) {
        samplingInterval = MINIMUM_SAMPLING_INTERVAL;
      }
    } else {
      //Firmata.sendString("Not enough data");
    }
    break;
  case EXTENDED_ANALOG:
    if (argc > 1) {
      int val = argv[1];
      if (argc > 2) val |= (argv[2] << 7);
      if (argc > 3) val |= (argv[3] << 14);
      analogWriteCallback(argv[0], val);
    }
    break;
  case CAPABILITY_QUERY:
    Serial.write(START_SYSEX);
    Serial.write(CAPABILITY_RESPONSE);
    for (byte pin=0; pin < TOTAL_PINS; pin++) {
      if (IS_PIN_DIGITAL(pin)) {
        Serial.write((byte)INPUT);
        Serial.write(1);
        Serial.write((byte)OUTPUT);
        Serial.write(1);
      }
      if (IS_PIN_ANALOG(pin)) {
        Serial.write(ANALOG);
        Serial.write(10);
      }
      if (IS_PIN_PWM(pin)) {
        Serial.write(PWM);
        Serial.write(8);
      }
      if (IS_PIN_SERVO(pin)) {
        Serial.write(SERVO);
        Serial.write(14);
      }
      if (IS_PIN_I2C(pin)) {
        Serial.write(I2C);
        Serial.write(1);  // to do: determine appropriate value
      }
      Serial.write(127);
    }
    Serial.write(END_SYSEX);
    break;
  case PIN_STATE_QUERY:
    if (argc > 0) {
      byte pin=argv[0];
      Serial.write(START_SYSEX);
      Serial.write(PIN_STATE_RESPONSE);
      Serial.write(pin);
      if (pin < TOTAL_PINS) {
        Serial.write((byte)pinConfig[pin]);
	Serial.write((byte)pinState[pin] & 0x7F);
	if (pinState[pin] & 0xFF80) Serial.write((byte)(pinState[pin] >> 7) & 0x7F);
	if (pinState[pin] & 0xC000) Serial.write((byte)(pinState[pin] >> 14) & 0x7F);
      }
      Serial.write(END_SYSEX);
    }
    break;
  case ANALOG_MAPPING_QUERY:
    Serial.write(START_SYSEX);
    Serial.write(ANALOG_MAPPING_RESPONSE);
    for (byte pin=0; pin < TOTAL_PINS; pin++) {
      Serial.write(IS_PIN_ANALOG(pin) ? PIN_TO_ANALOG(pin) : 127);
    }
    Serial.write(END_SYSEX);
    break;
  }
}

void enableI2CPins()
{
  byte i;
  // is there a faster way to do this? would probaby require importing
  // Arduino.h to get SCL and SDA pins
  for (i=0; i < TOTAL_PINS; i++) {
    if(IS_PIN_I2C(i)) {
      // mark pins as i2c so they are ignore in non i2c data requests
      setPinModeCallback(i, I2C);
    }
  }

  isI2CEnabled = true;

  // is there enough time before the first I2C request to call this here?
  Wire.begin();
}

/* disable the i2c pins so they can be used for other functions */
void disableI2CPins() {
    isI2CEnabled = false;
    // disable read continuous mode for all devices
    queryIndex = -1;
    // uncomment the following if or when the end() method is added to Wire library
    // Wire.end();
}

/*==============================================================================
 * SETUP()
 *============================================================================*/

void systemResetCallback()
{
  // initialize a defalt state
  // TODO: option to load config from EEPROM instead of default
  if (isI2CEnabled) {
  	disableI2CPins();
  }
  for (byte i=0; i < TOTAL_PORTS; i++) {
    reportPINs[i] = false;      // by default, reporting off
    portConfigInputs[i] = 0;	// until activated
    previousPINs[i] = 0;
  }
  // pins with analog capability default to analog input
  // otherwise, pins default to digital output
  for (byte i=0; i < TOTAL_PINS; i++) {
    if (IS_PIN_ANALOG(i)) {
      // turns off pullup, configures everything
      setPinModeCallback(i, ANALOG);
    } else {
      // sets the output to 0, configures portConfigInputs
      setPinModeCallback(i, OUTPUT);
    }
  }
  // by default, do not report any analog inputs
  analogInputsToReport = 0;

  /* send digital inputs to set the initial state on the host computer,
   * since once in the loop(), this firmware will only send on change */
  /*
  TODO: this can never execute, since no pins default to digital input
        but it will be needed when/if we support EEPROM stored config
  for (byte i=0; i < TOTAL_PORTS; i++) {
    outputPort(i, readPort(i, portConfigInputs[i]), true);
  }
  */
}

void setup()
{
  Firmata.setFirmwareVersion(FIRMATA_MAJOR_VERSION, FIRMATA_MINOR_VERSION);

  Firmata.attach(ANALOG_MESSAGE, analogWriteCallback);
  Firmata.attach(DIGITAL_MESSAGE, digitalWriteCallback);
  Firmata.attach(REPORT_ANALOG, reportAnalogCallback);
  Firmata.attach(REPORT_DIGITAL, reportDigitalCallback);
  Firmata.attach(SET_PIN_MODE, setPinModeCallback);
  Firmata.attach(START_SYSEX, sysexCallback);
  Firmata.attach(SYSTEM_RESET, systemResetCallback);

  Firmata.begin(57600);
  systemResetCallback();  // reset to default config
}

/*==============================================================================
 * LOOP()
 *============================================================================*/
void loop()
{
  byte pin, analogPin;

  /* DIGITALREAD - as fast as possible, check for changes and output them to the
   * FTDI buffer using Serial.print()  */
  checkDigitalInputs();

  /* SERIALREAD - processing incoming messagse as soon as possible, while still
   * checking digital inputs.  */
  while(Firmata.available())
    Firmata.processInput();

  /* SEND FTDI WRITE BUFFER - make sure that the FTDI buffer doesn't go over
   * 60 bytes. use a timer to sending an event character every 4
// ... (truncated)
```

---

## HIDSubDescriptor
*From: HID.h*

### Public Variables

- `const void* data`
- `const uint16_t length`

---

## HID_
*From: HID.h*

### Methods

- `int begin(void)`
- `int SendReport(uint8_t id, const void* data, int len)`
- `void AppendDescriptor(HIDSubDescriptor* node)`

---

## LedControl
*From: LedControl.h*

Driver for up to 8 daisy-chained MAX7219/MAX7221 LED display controllers. Uses bit-banged SPI (no hardware SPI dependency). Supports matrix LED grids and 7-segment displays. Each device is addressed by an index (0 = first in chain). All devices start in shutdown mode; call shutdown(addr, false) to wake them.

### Methods

- `int getDeviceCount()` — Return the number of devices in the daisy chain.
  - Returns: Number of MAX7219/7221 devices this instance controls.
- `void shutdown(int addr, bool status)` — Set shutdown (power-saving) mode for one device.
  - `addr`: Device index (0..maxDevices-1).
  - `status`: true = power-down mode; false = normal operation.
- `void setScanLimit(int addr, int limit)` — Set the number of digits (rows) driven by the scan oscillator.
  - `addr`: Device index (0..maxDevices-1).
  - `limit`: Number of digits to scan (0..7 → 1..8 digits active).
  - Note: Reducing the scan limit increases brightness of active digits but causes flicker if set below the actual digit count in use.
- `void setIntensity(int addr, int intensity)` — Set the display intensity (PWM duty cycle).
  - `addr`: Device index (0..maxDevices-1).
  - `intensity`: Brightness level 0 (dimmest) to 15 (brightest).
- `void clearDisplay(int addr)` — Switch all LEDs off on the specified device.
  - `addr`: Device index (0..maxDevices-1).
- `void setLed(int addr, int row, int col, boolean state)` — Set the state of a single LED in the matrix.
  - `addr`: Device index (0..maxDevices-1).
  - `row`: Row of the LED (0..7).
  - `col`: Column of the LED (0..7).
  - `state`: true = LED on; false = LED off.
- `void setRow(int addr, int row, byte value)` — Set all 8 LEDs in a row simultaneously.
  - `addr`: Device index (0..maxDevices-1).
  - `row`: Row to update (0..7).
  - `value`: Bitmask: bit 7 = column 0, bit 0 = column 7.
- `void setColumn(int addr, int col, byte value)` — Set all 8 LEDs in a column simultaneously.
  - `addr`: Device index (0..maxDevices-1).
  - `col`: Column to update (0..7).
  - `value`: Bitmask: bit 7 = row 0, bit 0 = row 7.
- `void setDigit(int addr, int digit, byte value, boolean dp)` — Display a hexadecimal digit (0–F) on a 7-segment display.
  - `addr`: Device index (0..maxDevices-1).
  - `digit`: Digit position (0..7, left to right).
  - `value`: Hex value to display (0x00..0x0F).
  - `dp`: true = illuminate the decimal point.
- `void setChar(int addr, int digit, char value, boolean dp)` — Display an ASCII character on a 7-segment display.
  - `addr`: Device index (0..maxDevices-1).
  - `digit`: Digit position (0..7, left to right).
  - `value`: ASCII character. Renderable set: 0–9, A b c d E F H L P . - _ space.
  - `dp`: true = illuminate the decimal point.
  - Note: Characters outside the renderable set display as blank.

### Example sketch: led_control.ino

```cpp
#include <LedControl.h>

#define DATA_PIN 11   ///< MAX7219 DIN
#define CLK_PIN  13   ///< MAX7219 CLK
#define CS_PIN   10   ///< MAX7219 LOAD/CS

LedControl lc(DATA_PIN, CLK_PIN, CS_PIN, 1);

void setup() {
    lc.shutdown(0, false);       // Wake from power-down
    lc.setIntensity(0, 4);       // Mid brightness
    lc.clearDisplay(0);

    // Write a digit: '4' at position 0, no decimal point
    lc.setDigit(0, 0, 4, false);
    // Write a character: 'A' at position 1
    lc.setChar(0, 1, 'A', false);
    // Light individual LED: row 3, column 5
    lc.setLed(0, 3, 5, true);
    // Set an entire row
    lc.setRow(0, 7, B10101010);
}

void loop() {
}
```

---

## MAX1416
*From: MAX1416.h*

Driver for the Maxim MAX1416 dual-channel 16-bit Sigma-Delta ADC.

### Methods

- `void init()` — Initialise the MAX1416 and configure it for free-running conversion on channel 1.
  - Note: Sends a reset sequence (8 × 0xFF bytes), sets the clock register to 60 Hz notch, and writes the setup register for unbuffered self-calibrating free-running mode.
- `void selectChannel(bool chan)` — Select the active ADC channel.
  - `chan`: false = channel 0, true = channel 1.
  - Note: Implementation not provided; use readChannel() to switch channels at read time.
- `uint16_t readChannel(uint8_t chan, bool nexchan=0)` — Read the most recent conversion result for a channel and optionally switch channels.
  - `chan`: Channel to read (0 or 1).
  - `nexchan`: If true, switch to the other channel after reading (default false).
  - Returns: 16-bit conversion result. Returns the last cached value if `chan` is not active.
  - Note: Check DRDY low before calling to avoid reading a stale cached value.
- `uint8_t readCmd(uint8_t cmd)` — Send a command byte and read the response byte.
  - `cmd`: Command byte to write to the COMM register.
  - Returns: Byte shifted in during the command write.

### Public Variables

- `uint8_t _mDrdy` — Data-ready pin number (INPUT_PULLUP; LOW when conversion complete)
- `uint8_t _mCs` — Chip-select pin number (OUTPUT; driven LOW during SPI transfers)

### Example sketch: max1416_read_channels.ino

```cpp
#include <SPI.h>
#include <TLC5940.h>
#include <MAX1416.h>

#define DRDY_PIN  9   ///< Data-ready pin (active low, open-drain)
#define CS_PIN    10  ///< Chip-select pin (active low)

MAX1416 adc(DRDY_PIN, CS_PIN);

void setup() {
    Serial.begin(115200);
    adc.init();
}

void loop() {
    if (digitalRead(DRDY_PIN) == LOW) {
        uint16_t ch0 = adc.readChannel(0, true);
        uint16_t ch1 = adc.readChannel(1, true);
        Serial.print("CH0="); Serial.print(ch0);
        Serial.print(" CH1="); Serial.println(ch1);
    }
    delay(100);
}
```

---

## MCDUSubsystem
*From: MCDUSubsystem.h*

MCDU display subsystem manager for ARINC 739 page and line state.

### Methods

- `void updateCharsContent(uint8_t line, uint8_t startChar, char *data)` — Update the character content of a line starting at the given position.
  - `line`: Line index (0–13; 0 = title line, 13 = scratchpad).
  - `startChar`: Starting character position within the line.
  - `data`: Pointer to the character data to copy in.
- `void updateCharsFormat(uint8_t line, uint8_t startChar, uint8_t color, uint8_t *format)` — Update the colour and format attributes for characters on a line.
  - `line`: Line index (0–13).
  - `startChar`: Starting character position.
  - `color`: Colour code (MCDU_BLACK … MCDU_WHITE).
  - `format`: Pointer to format byte array (MCDU_REVERSE, MCDU_UNDERSCORE, MCDU_FLASHING).
- `char* getLine(uint8_t line)` — Return the full 24-character content string for a line.
  - `line`: Line index (0–13).
  - Returns: Pointer to the line content buffer.
- `char* getChars(uint8_t line, uint8_t startpos, uint8_t count)` — Return a sub-range of characters from a line.
  - `line`: Line index (0–13).
  - `startpos`: Starting character position.
  - `count`: Number of characters to return.
  - Returns: Pointer to the character data.
- `uint8_t* getLineFormat(uint8_t line)` — Return the format byte array for a line.
  - `line`: Line index (0–13).
  - Returns: Pointer to the format array (24 bytes, each byte = colour<<4 | format flags).
- `char* getNextDirtyLine()` — Return the content of the next dirty line and clear its dirty flag.
  - Returns: Pointer to the line content, or `NULL` if no dirty lines remain.
- `char* getNextDirtyChars()` — Return the next chunk of dirty characters and clear their dirty flags.
  - Returns: Pointer to the character data, or `NULL` if no dirty characters remain.

---

## MCP23S17
*From: MCP23S17.h*

### Methods

- `void begin(uint8_t slave_select,  byte aaa_hw_addr)`
- `void port(uint16_t value)`
- `uint16_t port()`
- `void pinMode(uint8_t pin, bool mode)`
- `void digitalWrite(uint8_t pin, bool value)`
- `int digitalRead(uint8_t pin)`
- `boolean intFlag(byte pin)`
- `uint16_t intFlag()`
- `uint16_t intCapture()`
- `uint16_t intInterpret()`
- `uint16_t intValid()`
- `uint16_t read_addr(byte addr)`
- `uint16_t debug(byte addr)`

---

## MCP3008
*From: MCP3008.h*

Driver for the Microchip MCP3008 8-channel 10-bit SPI ADC.

### Methods

- `void init()` — Initialise the ADC: configure CS as output (idle LOW to match init state).
  - Note: AVR: does not call SPI.begin() — the sketch must call SPI.begin() and optionally SPI.setClockDivider() before the first readADC() call.
- `uint16_t readADC(int pin, int type=SINGLE)` — Read one ADC channel.
  - `pin`: Channel number 0–7.
  - `type`: `SINGLE` (default) for single-ended measurement, or
  - Returns: 10-bit ADC result in the range 0–1023.
  - Note: The SPI transaction is protected by cli()/SREG restore for its duration. SPI must already be initialised by the sketch before this is called.

### Example sketch: mcp3008_read_channels.ino

```cpp
#include <SPI.h>
#include <MCP3008.h>

MCP3008 adc(10);            ///< MCP3008 with CS on pin 10 (SS).

void setup() {
    Serial.begin(115200);
    SPI.begin();
    SPI.setClockDivider(SPI_CLOCK_DIV8);    // 2 MHz — MCP3008 max at 5 V
    adc.init();
}

void loop() {
    for (int ch = 0; ch < 8; ch++) {
        uint16_t val = adc.readADC(ch);
        Serial.print("CH");
        Serial.print(ch);
        Serial.print("=");
        Serial.print(val);
        if (ch < 7) Serial.print("  ");
    }
    Serial.println();
    delay(1000);
}
```

---

## MCP3208
*From: MCP3208.h*

Driver for the Microchip MCP3208 8-channel 12-bit SPI ADC.

### Methods

- `void init()` — Initialise the ADC: configure CS as output.
  - Note: AVR only sets the CS direction — the SPI peripheral must already be initialised by the sketch or another library before readAdc.
- `uint16_t getValue(byte pin)` — Get the last cached reading for a channel (no bus transaction).
  - `pin`: Channel 0–7.
  - Returns: Cached 12-bit reading (0..4095), or 0 if `pin` is out of range.
- `uint16_t readAdc(int pin, int type=SINGLE)` — Perform a live SPI conversion of one channel.
  - `pin`: Channel 0–7.
  - `type`: SINGLE or DIFF.
  - Returns: 12-bit ADC reading (0..4095); also cached for MCP3208::getValue "getValue()".

### Example sketch: mcp3208_read_channels.ino

```cpp
#include <SPI.h>
#include <MCP3208.h>

MCP3208 adc(10);                            // CS on pin 10 (hardware SS)

void setup() {
    Serial.begin(19200);
    SPI.begin();                            // MCP3208 (AVR) relies on the SPI peripheral being set up here
    SPI.setClockDivider(SPI_CLOCK_DIV8);    // 16 MHz / 8 = 2 MHz (MCP3208 max at 5 V)
    adc.init();                             // configure the CS pin
}

void loop() {
    for (byte ch = 0; ch < 8; ch++) {
        uint16_t v = adc.readAdc(ch);       // 12-bit reading, 0..4095
        Serial.print("CH");
        Serial.print(ch);
        Serial.print('=');
        Serial.print(v);
        Serial.print(ch < 7 ? "  " : "\n");
    }
    delay(1000);
}
```

---

## MCP4922
*From: MCP4922.h*

Driver for the Microchip MCP4922 dual 12-bit voltage-output DAC.

### Methods

- `void setValue(bool channel, uint16_t val)` — Set the 12-bit DAC output value for a channel.
  - `channel`: 0 = DACA, 1 = DACB (non-zero treated as DACB).
  - `val`: 12-bit DAC code (0–4095). Values above 4095 are silently masked to the lower 12 bits.
  - Note: Calls `update()` immediately.
- `void setGain(bool channel, bool gain)` — Set the output gain for a channel.
  - `channel`: 0 = DACA, 1 = DACB.
  - `gain`: true = 1× (VOUT = VREF * D / 4096), false = 2× (VOUT = 2 * VREF * D / 4096).
  - Note: Calls `update()` immediately.
- `void setBuffered(bool channel, bool buffered)` — Enable or disable the VREF input buffer for a channel.
  - `channel`: 0 = DACA, 1 = DACB.
  - `buffered`: true = buffered VREF input.
  - Note: Calls `update()` immediately.
- `void enabled(bool channel, bool state)` — Enable or disable (shutdown) a single DAC channel output.
  - `channel`: 0 = DACA, 1 = DACB.
  - `state`: true = active (VOUT available), false = shutdown (VOUT hi-Z via internal 500 kΩ).
  - Note: Calls `update()` immediately.
- `void enabledAll(bool state)` — Enable or disable both DAC channel outputs simultaneously.
  - `state`: true = both channels active, false = both shutdown.
  - Note: Issues two SPI transfers (one per channel).
- `void update(uint8_t channel)` — Transmit the cached 16-bit command word for a channel via SPI.
  - `channel`: 0 = DACA, 1 = DACB.
  - Note: AVR: disables interrupts via SREG/cli() for the duration of the SPI transfer (SPDR/SPSR/SPIF). SREG is restored on return.

### Public Variables

- `* configuration` — Construct with explicit per-channel gain, buffer, and shutdown

### Example sketch: mcp4922_read_channels.ino

```cpp
#include <SPI.h>
#include <MCP4922.h>

#define CS_PIN 18  ///< Chip-select pin — A4 (D18), active low

MCP4922 dac(CS_PIN);

void setup() {
    Serial.begin(115200);
    SPI.begin();
    dac.enabledAll(true);          // wake both channels
    dac.setGain(0, true);          // channel A: 1x gain (VOUT = VREF * code / 4096)
    dac.setGain(1, true);          // channel B: 1x gain
    dac.setBuffered(0, false);     // channel A: unbuffered VREF
    dac.setBuffered(1, false);     // channel B: unbuffered VREF
    dac.setValue(1, 2048);         // channel B: mid-scale (hold constant)
}

void loop() {
    for (uint16_t code = 0; code <= 4095; code += 64) {
        dac.setValue(0, code);
        Serial.print("CH_A="); Serial.print(code);
        Serial.print(" CH_B="); Serial.println(2048);
        delay(20);
    }
}
```

---

## MT8870
*From: MT8870.h*

### Methods

- `void begin(uint8_t STQ, uint8_t Q1, uint8_t Q2, uint8_t Q3, uint8_t Q4)`
- `bool available()`
- `char read()`
- `uint8_t readRaw()`
- `uint8_t lastRaw()`
- `uint32_t lastTimeRead()`

---

## MicroTemp
*From: MicroTemp.h*

Microcontroller internal temperature sensor reader. Checks elapsed time via an `SSTimer;` when the timer expires it reads the MCU's internal temperature sensor, applies offset and gain, and sends the result to PSX as `Qe31=<ip>;<temp_degC>`.

### Methods

- `void checkAndSendTemp()` — If the 5-second timer has expired, read and send temperature, then reset the timer.
- `void setTempOffset(int16_t offset)` — Set the fixed temperature offset (°C) applied after gain scaling.
- `void setTempGain(int16_t gain_x100)` — Set the gain multiplier expressed as 100× the desired factor (e.g. 110 = ×1.10).

---

## NewPing
*From: NewPing.h*

### Methods

- `unsigned int ping()`
- `unsigned long ping_cm()`
- `unsigned long ping_in()`
- `unsigned long ping_median(uint8_t it = 5)`
- `unsigned int convert_cm(unsigned int echoTime)`
- `unsigned int convert_in(unsigned int echoTime)`
- `boolean check_timer()`
- `static void timer_stop()`

### Public Variables

- `unsigned long ping_result`

---

## ODriveCAN
*From: ODriveCAN.h*

Clear all errors on the ODrive. This function returns immediately and does not check if the ODrive received the CAN message.

### Methods

- `bool clearErrors()` — Clear all errors on the ODrive. This function returns immediately and does not check if the ODrive received the CAN message.
- `bool setState(ODriveAxisState requested_state)` — Tells the ODrive to change its axis state. This function returns immediately and does not check if the ODrive received the CAN message.
- `bool setControllerMode(uint8_t control_mode, uint8_t input_mode)` — Sets the control mode and input mode of the ODrive. This function returns immediately and does not check if the ODrive received the CAN message.
- `bool setPosition(float position, float velocity_feedforward = 0.0f, float torque_feedforward = 0.0f)` — Sends a position setpoint with optional velocity and torque feedforward. This function returns immediately and does not check if the ODrive received the CAN message.
- `bool setVelocity(float velocity, float torque_feedforward = 0.0f)` — Sends a velocity setpoint with optional torque feedforward. This function returns immediately and does not check if the ODrive received the CAN message.
- `bool setTorque(float torque)` — Sends a torque setpoint to the ODrive. This function returns immediately and does not check if the ODrive received the CAN message.
- `bool trapezoidalMove(float position)` — Initiates a trapezoidal trajectory move to a specified position. This function returns immediately and does not check if the ODrive received the CAN message.
- `void onReceive(uint32_t id, uint8_t length, const uint8_t* data)` — Processes received CAN messages for the ODrive.

### Public Variables

- `return true`

### Example sketch: SineWaveCAN.ino

```cpp
#include <Arduino.h>
#include "ODriveCAN.h"

// Documentation for this example can be found here:
// https://docs.odriverobotics.com/v/latest/guides/arduino-can-guide.html

/* Configuration of example sketch -------------------------------------------*/

// CAN bus baudrate. Make sure this matches for every device on the bus
#define CAN_BAUDRATE 250000

// ODrive node_id for odrv0
#define ODRV0_NODE_ID 0

// Uncomment below the line that corresponds to your hardware.
// See also "Board-specific settings" to adapt the details for your hardware setup.

// #define IS_TEENSY_BUILTIN // Teensy boards with built-in CAN interface (e.g. Teensy 4.1). See below to select which interface to use.
// #define IS_ARDUINO_BUILTIN // Arduino boards with built-in CAN interface (e.g. Arduino Uno R4 Minima)
// #define IS_MCP2515 // Any board with external MCP2515 based extension module. See below to configure the module.

/* Board-specific includes ---------------------------------------------------*/

#if defined(IS_TEENSY_BUILTIN) + defined(IS_ARDUINO_BUILTIN) + defined(IS_MCP2515) != 1
#warning "Select exactly one hardware option at the top of this file."

#if CAN_HOWMANY > 0 || CANFD_HOWMANY > 0
#define IS_ARDUINO_BUILTIN
#warning "guessing that this uses HardwareCAN"
#else
#error "cannot guess hardware version"
#endif

#endif

#ifdef IS_ARDUINO_BUILTIN
// See https://github.com/arduino/ArduinoCore-API/blob/master/api/HardwareCAN.h
// and https://github.com/arduino/ArduinoCore-renesas/tree/main/libraries/Arduino_CAN

#include <Arduino_CAN.h>
#include <ODriveHardwareCAN.hpp>
#endif // IS_ARDUINO_BUILTIN

#ifdef IS_MCP2515
// See https://github.com/sandeepmistry/arduino-CAN/
#include "MCP2515.h"
#include "ODriveMCPCAN.hpp"
#endif // IS_MCP2515

#ifdef IS_TEENSY_BUILTIN
// See https://github.com/tonton81/FlexCAN_T4
// clone https://github.com/tonton81/FlexCAN_T4.git into /src
#include <FlexCAN_T4.h>
#include "ODriveFlexCAN.hpp"
struct ODriveStatus; // hack to prevent teensy compile error
#endif // IS_TEENSY_BUILTIN

/* Board-specific settings ---------------------------------------------------*/

/* Teensy */

#ifdef IS_TEENSY_BUILTIN

FlexCAN_T4<CAN1, RX_SIZE_256, TX_SIZE_16> can_intf;

bool setupCan() {
  can_intf.begin();
  can_intf.setBaudRate(CAN_BAUDRATE);
  can_intf.setMaxMB(16);
  can_intf.enableFIFO();
  can_intf.enableFIFOInterrupt();
  can_intf.onReceive(onCanMessage);
  return true;
}

#endif // IS_TEENSY_BUILTIN

/* MCP2515-based extension modules -*/

#ifdef IS_MCP2515

MCP2515Class& can_intf = CAN;

// chip select pin used for the MCP2515
#define MCP2515_CS 10

// interrupt pin used for the MCP2515
// NOTE: not all Arduino pins are interruptable, check the documentation for your board!
#define MCP2515_INT 2

// freqeuncy of the crystal oscillator on the MCP2515 breakout board.
// common values are: 16 MHz, 12 MHz, 8 MHz
#define MCP2515_CLK_HZ 8000000

static inline void receiveCallback(int packet_size) {
  if (packet_size > 8) {
    return; // not supported
  }
  CanMsg msg = {.id = (unsigned int)CAN.packetId(), .len = (uint8_t)packet_size};
  CAN.readBytes(msg.buffer, packet_size);
  onCanMessage(msg);
}

bool setupCan() {
  // configure and initialize the CAN bus interface
  CAN.setPins(MCP2515_CS, MCP2515_INT);
  CAN.setClockFrequency(MCP2515_CLK_HZ);
  if (!CAN.begin(CAN_BAUDRATE)) {
    return false;
  }

  CAN.onReceive(receiveCallback);
  return true;
}

#endif // IS_MCP2515

/* Arduinos with built-in CAN */

#ifdef IS_ARDUINO_BUILTIN

HardwareCAN& can_intf = CAN;

bool setupCan() {
  return can_intf.begin((CanBitRate)CAN_BAUDRATE);
}

#endif

/* Example sketch ------------------------------------------------------------*/

// Instantiate ODrive objects
ODriveCAN odrv0(wrap_can_intf(can_intf), ODRV0_NODE_ID); // Standard CAN message ID
ODriveCAN* odrives[] = {&odrv0}; // Make sure all ODriveCAN instances are accounted for here

struct ODriveUserData {
  Heartbeat_msg_t last_heartbeat;
  bool received_heartbeat = false;
  Get_Encoder_Estimates_msg_t last_feedback;
  bool received_feedback = false;
};

// Keep some application-specific user data for every ODrive.
ODriveUserData odrv0_user_data;

// Called every time a Heartbeat message arrives from the ODrive
void onHeartbeat(Heartbeat_msg_t& msg, void* user_data) {
  ODriveUserData* odrv_user_data = static_cast<ODriveUserData*>(user_data);
  odrv_user_data->last_heartbeat = msg;
  odrv_user_data->received_heartbeat = true;
}

// Called every time a feedback message arrives from the ODrive
void onFeedback(Get_Encoder_Estimates_msg_t& msg, void* user_data) {
  ODriveUserData* odrv_user_data = static_cast<ODriveUserData*>(user_data);
  odrv_user_data->last_feedback = msg;
  odrv_user_data->received_feedback = true;
}

// Called for every message that arrives on the CAN bus
void onCanMessage(const CanMsg& msg) {
  for (auto odrive: odrives) {
    onReceive(msg, *odrive);
  }
}

void setup() {
  Serial.begin(115200);

  // Wait for up to 3 seconds for the serial port to be opened on the PC side.
  // If no PC connects, continue anyway.
  for (int i = 0; i < 30 && !Serial; ++i) {
    delay(100);
  }
  delay(200);

  Serial.println("Starting ODriveCAN demo");

  // Register callbacks for the heartbeat and encoder feedback messages
  odrv0.onFeedback(onFeedback, &odrv0_user_data);
  odrv0.onStatus(onHeartbeat, &odrv0_user_data);

  // Configure and initialize the CAN bus interface. This function depends on
  // your hardware and the CAN stack that you're using.
  if (!setupCan()) {
    Serial.println("CAN failed to initialize: reset required");
    while (true); // spin indefinitely
  }

  Serial.println("Waiting for ODrive...");
  while (!odrv0_user_data.received_heartbeat) {
    pumpEvents(can_intf);
    delay(100);
  }

  Serial.println("found ODrive");

  // request bus voltage and current (1sec timeout)
  Serial.println("attempting to read bus voltage and current");
  Get_Bus_Voltage_Current_msg_t vbus;
  if (!odrv0.request(vbus, 1)) {
    Serial.println("vbus request failed!");
    while (true); // spin indefinitely
  }

  Serial.print("DC voltage [V]: ");
  Serial.println(vbus.Bus_Voltage);
  Serial.print("DC current [A]: ");
  Serial.println(vbus.Bus_Current);

  Serial.println("Enabling closed loop control...");
  while (odrv0_user_data.last_heartbeat.Axis_State != ODriveAxisState::AXIS_STATE_CLOSED_LOOP_CONTROL) {
    odrv0.clearErrors();
    delay(1);
    odrv0.setState(ODriveAxisState::AXIS_STATE_CLOSED_LOOP_CONTROL);

    // Pump events for 150ms. This delay is needed for two reasons;
    // 1. If there is an error condition, such as missing DC power, the ODrive might
    //    briefly attempt to enter CLOSED_LOOP_CONTROL state, so we can't rely
    //    on the first heartbeat response, so we want to receive at least two
    //    heartbeats (100ms default interval).
    // 2. If the bus is congested, the setState command won't get through
    //    immediately but can be delayed.
    for (int i = 0; i < 15; ++i) {
      delay(10);
      pumpEvents(can_intf);
    }
  }

  Serial.println("ODrive running!");
}

void loop() {
  pumpEvents(can_intf); // This is required on some platforms to handle incoming feedback CAN messages

  float SINE_PERIOD = 2.0f; // Period of the position command sine wave in seconds

  float t = 0.001 * millis();

  float phase = t * (TWO_PI / SINE_PERIOD);

  odrv0.setPosition(
    sin(phase), // position
    cos(phase) * (TWO_PI / SINE_PERIOD) // velocity feedforward (optional)
  );

  // print position and velocity for Serial Plotter
  if (odrv0_user_data.received_feedback) {
    Get_Encoder_Estimates_msg_t feedback = odrv0_user_data.last_feedback;
    odrv0_user_data.received_feedback = false;
    Serial.print("odrv0-pos:");
    Serial.print(feedback.Pos_Estimate);
    Serial.print(",");
    Serial.print("odrv0-vel:");
    Serial.println(feedback.Vel_Estimate);
  }
}
```

---

## ODriveCAN
*From: ODriveCAN.h*

Clear all errors on the ODrive. This function returns immediately and does not check if the ODrive received the CAN message.

### Methods

- `bool clearErrors()` — Clear all errors on the ODrive. This function returns immediately and does not check if the ODrive received the CAN message.
- `bool setState(ODriveAxisState requested_state)` — Tells the ODrive to change its axis state. This function returns immediately and does not check if the ODrive received the CAN message.
- `bool setControllerMode(uint8_t control_mode, uint8_t input_mode)` — Sets the control mode and input mode of the ODrive. This function returns immediately and does not check if the ODrive received the CAN message.
- `bool setPosition(float position, float velocity_feedforward = 0.0f, float torque_feedforward = 0.0f)` — Sends a position setpoint with optional velocity and torque feedforward. This function returns immediately and does not check if the ODrive received the CAN message.
- `bool setVelocity(float velocity, float torque_feedforward = 0.0f)` — Sends a velocity setpoint with optional torque feedforward. This function returns immediately and does not check if the ODrive received the CAN message.
- `bool setTorque(float torque)` — Sends a torque setpoint to the ODrive. This function returns immediately and does not check if the ODrive received the CAN message.
- `bool trapezoidalMove(float position)` — Initiates a trapezoidal trajectory move to a specified position. This function returns immediately and does not check if the ODrive received the CAN message.
- `void onReceive(uint32_t id, uint8_t length, const uint8_t* data)` — Processes received CAN messages for the ODrive.

### Public Variables

- `return true`

### Example sketch: SineWaveCAN.ino

```cpp
#include <Arduino.h>
#include "ODriveCAN.h"

// Documentation for this example can be found here:
// https://docs.odriverobotics.com/v/latest/guides/arduino-can-guide.html

/* Configuration of example sketch -------------------------------------------*/

// CAN bus baudrate. Make sure this matches for every device on the bus
#define CAN_BAUDRATE 250000

// ODrive node_id for odrv0
#define ODRV0_NODE_ID 0

// Uncomment below the line that corresponds to your hardware.
// See also "Board-specific settings" to adapt the details for your hardware setup.

// #define IS_TEENSY_BUILTIN // Teensy boards with built-in CAN interface (e.g. Teensy 4.1). See below to select which interface to use.
// #define IS_ARDUINO_BUILTIN // Arduino boards with built-in CAN interface (e.g. Arduino Uno R4 Minima)
// #define IS_MCP2515 // Any board with external MCP2515 based extension module. See below to configure the module.

/* Board-specific includes ---------------------------------------------------*/

#if defined(IS_TEENSY_BUILTIN) + defined(IS_ARDUINO_BUILTIN) + defined(IS_MCP2515) != 1
#warning "Select exactly one hardware option at the top of this file."

#if CAN_HOWMANY > 0 || CANFD_HOWMANY > 0
#define IS_ARDUINO_BUILTIN
#warning "guessing that this uses HardwareCAN"
#else
#error "cannot guess hardware version"
#endif

#endif

#ifdef IS_ARDUINO_BUILTIN
// See https://github.com/arduino/ArduinoCore-API/blob/master/api/HardwareCAN.h
// and https://github.com/arduino/ArduinoCore-renesas/tree/main/libraries/Arduino_CAN

#include <Arduino_CAN.h>
#include <ODriveHardwareCAN.hpp>
#endif // IS_ARDUINO_BUILTIN

#ifdef IS_MCP2515
// See https://github.com/sandeepmistry/arduino-CAN/
#include "MCP2515.h"
#include "ODriveMCPCAN.hpp"
#endif // IS_MCP2515

#ifdef IS_TEENSY_BUILTIN
// See https://github.com/tonton81/FlexCAN_T4
// clone https://github.com/tonton81/FlexCAN_T4.git into /src
#include <FlexCAN_T4.h>
#include "ODriveFlexCAN.hpp"
struct ODriveStatus; // hack to prevent teensy compile error
#endif // IS_TEENSY_BUILTIN

/* Board-specific settings ---------------------------------------------------*/

/* Teensy */

#ifdef IS_TEENSY_BUILTIN

FlexCAN_T4<CAN1, RX_SIZE_256, TX_SIZE_16> can_intf;

bool setupCan() {
  can_intf.begin();
  can_intf.setBaudRate(CAN_BAUDRATE);
  can_intf.setMaxMB(16);
  can_intf.enableFIFO();
  can_intf.enableFIFOInterrupt();
  can_intf.onReceive(onCanMessage);
  return true;
}

#endif // IS_TEENSY_BUILTIN

/* MCP2515-based extension modules -*/

#ifdef IS_MCP2515

MCP2515Class& can_intf = CAN;

// chip select pin used for the MCP2515
#define MCP2515_CS 10

// interrupt pin used for the MCP2515
// NOTE: not all Arduino pins are interruptable, check the documentation for your board!
#define MCP2515_INT 2

// freqeuncy of the crystal oscillator on the MCP2515 breakout board.
// common values are: 16 MHz, 12 MHz, 8 MHz
#define MCP2515_CLK_HZ 8000000

static inline void receiveCallback(int packet_size) {
  if (packet_size > 8) {
    return; // not supported
  }
  CanMsg msg = {.id = (unsigned int)CAN.packetId(), .len = (uint8_t)packet_size};
  CAN.readBytes(msg.buffer, packet_size);
  onCanMessage(msg);
}

bool setupCan() {
  // configure and initialize the CAN bus interface
  CAN.setPins(MCP2515_CS, MCP2515_INT);
  CAN.setClockFrequency(MCP2515_CLK_HZ);
  if (!CAN.begin(CAN_BAUDRATE)) {
    return false;
  }

  CAN.onReceive(receiveCallback);
  return true;
}

#endif // IS_MCP2515

/* Arduinos with built-in CAN */

#ifdef IS_ARDUINO_BUILTIN

HardwareCAN& can_intf = CAN;

bool setupCan() {
  return can_intf.begin((CanBitRate)CAN_BAUDRATE);
}

#endif

/* Example sketch ------------------------------------------------------------*/

// Instantiate ODrive objects
ODriveCAN odrv0(wrap_can_intf(can_intf), ODRV0_NODE_ID); // Standard CAN message ID
ODriveCAN* odrives[] = {&odrv0}; // Make sure all ODriveCAN instances are accounted for here

struct ODriveUserData {
  Heartbeat_msg_t last_heartbeat;
  bool received_heartbeat = false;
  Get_Encoder_Estimates_msg_t last_feedback;
  bool received_feedback = false;
};

// Keep some application-specific user data for every ODrive.
ODriveUserData odrv0_user_data;

// Called every time a Heartbeat message arrives from the ODrive
void onHeartbeat(Heartbeat_msg_t& msg, void* user_data) {
  ODriveUserData* odrv_user_data = static_cast<ODriveUserData*>(user_data);
  odrv_user_data->last_heartbeat = msg;
  odrv_user_data->received_heartbeat = true;
}

// Called every time a feedback message arrives from the ODrive
void onFeedback(Get_Encoder_Estimates_msg_t& msg, void* user_data) {
  ODriveUserData* odrv_user_data = static_cast<ODriveUserData*>(user_data);
  odrv_user_data->last_feedback = msg;
  odrv_user_data->received_feedback = true;
}

// Called for every message that arrives on the CAN bus
void onCanMessage(const CanMsg& msg) {
  for (auto odrive: odrives) {
    onReceive(msg, *odrive);
  }
}

void setup() {
  Serial.begin(115200);

  // Wait for up to 3 seconds for the serial port to be opened on the PC side.
  // If no PC connects, continue anyway.
  for (int i = 0; i < 30 && !Serial; ++i) {
    delay(100);
  }
  delay(200);

  Serial.println("Starting ODriveCAN demo");

  // Register callbacks for the heartbeat and encoder feedback messages
  odrv0.onFeedback(onFeedback, &odrv0_user_data);
  odrv0.onStatus(onHeartbeat, &odrv0_user_data);

  // Configure and initialize the CAN bus interface. This function depends on
  // your hardware and the CAN stack that you're using.
  if (!setupCan()) {
    Serial.println("CAN failed to initialize: reset required");
    while (true); // spin indefinitely
  }

  Serial.println("Waiting for ODrive...");
  while (!odrv0_user_data.received_heartbeat) {
    pumpEvents(can_intf);
    delay(100);
  }

  Serial.println("found ODrive");

  // request bus voltage and current (1sec timeout)
  Serial.println("attempting to read bus voltage and current");
  Get_Bus_Voltage_Current_msg_t vbus;
  if (!odrv0.request(vbus, 1)) {
    Serial.println("vbus request failed!");
    while (true); // spin indefinitely
  }

  Serial.print("DC voltage [V]: ");
  Serial.println(vbus.Bus_Voltage);
  Serial.print("DC current [A]: ");
  Serial.println(vbus.Bus_Current);

  Serial.println("Enabling closed loop control...");
  while (odrv0_user_data.last_heartbeat.Axis_State != ODriveAxisState::AXIS_STATE_CLOSED_LOOP_CONTROL) {
    odrv0.clearErrors();
    delay(1);
    odrv0.setState(ODriveAxisState::AXIS_STATE_CLOSED_LOOP_CONTROL);

    // Pump events for 150ms. This delay is needed for two reasons;
    // 1. If there is an error condition, such as missing DC power, the ODrive might
    //    briefly attempt to enter CLOSED_LOOP_CONTROL state, so we can't rely
    //    on the first heartbeat response, so we want to receive at least two
    //    heartbeats (100ms default interval).
    // 2. If the bus is congested, the setState command won't get through
    //    immediately but can be delayed.
    for (int i = 0; i < 15; ++i) {
      delay(10);
      pumpEvents(can_intf);
    }
  }

  Serial.println("ODrive running!");
}

void loop() {
  pumpEvents(can_intf); // This is required on some platforms to handle incoming feedback CAN messages

  float SINE_PERIOD = 2.0f; // Period of the position command sine wave in seconds

  float t = 0.001 * millis();

  float phase = t * (TWO_PI / SINE_PERIOD);

  odrv0.setPosition(
    sin(phase), // position
    cos(phase) * (TWO_PI / SINE_PERIOD) // velocity feedforward (optional)
  );

  // print position and velocity for Serial Plotter
  if (odrv0_user_data.received_feedback) {
    Get_Encoder_Estimates_msg_t feedback = odrv0_user_data.last_feedback;
    odrv0_user_data.received_feedback = false;
    Serial.print("odrv0-pos:");
    Serial.print(feedback.Pos_Estimate);
    Serial.print(",");
    Serial.print("odrv0-vel:");
    Serial.println(feedback.Vel_Estimate);
  }
}
```

---

## ODriveUART
*From: ODriveUART.h*

Constructs an ODriveUART instance that will communicate over the specified serial port.

### Methods

- `void clearErrors()` — Clears the error status of the ODrive and restarts the brake resistor if it was disabled due to an error.
- `void setPosition(float position)` — Sends a new position setpoint.
- `void setPosition(float position, float velocity_feedforward)` — Sends a new position setpoint with a velocity feedforward term.
- `void setPosition(float position, float velocity_feedforward, float torque_feedforward)` — Sends a new position setpoint with velocity and torque feedforward terms.
- `void setVelocity(float velocity)` — Sends a new velocity setpoint.
- `void setVelocity(float velocity, float torque_feedforward)` — Sends a new velocity setpoint with a torque feedforward term.
- `void setTorque(float torque)` — Sends a new torque setpoint.
- `void trapezoidalMove(float position)` — Puts the ODrive into trapezoidal trajectory mode and sends a new position setpoint.
- `ODriveFeedback getFeedback()` — Requests the latest position and velocity estimates. Returns pos = 0.0 and vel = 0.0 in case of a communication error.
- `String getParameterAsString(const String& path)`
- `void setParameter(const String& path, const String& value)`
- `void setState(ODriveAxisState requested_state)` — Tells the ODrive to change its axis state.
- `ODriveAxisState getState()` — Requests the current axis state from the ODrive. Returns AXIS_STATE_UNDEFINED in case of a communication error.

### Example sketch: SineWaveUART.ino

```cpp
#include <ODriveUART.h>
#include <SoftwareSerial.h>

// Documentation for this example can be found here:
// https://docs.odriverobotics.com/v/latest/guides/arduino-uart-guide.html

////////////////////////////////
// Set up serial pins to the ODrive
////////////////////////////////

// Below are some sample configurations.
// You can comment out the default one and uncomment the one you wish to use.
// You can of course use something different if you like
// Don't forget to also connect ODrive ISOVDD and ISOGND to Arduino 3.3V/5V and GND.

// Arduino without spare serial ports (such as Arduino UNO) have to use software serial.
// Note that this is implemented poorly and can lead to wrong data sent or read.
// pin 8: RX - connect to ODrive TX
// pin 9: TX - connect to ODrive RX
SoftwareSerial odrive_serial(8, 9);
int baudrate = 19200; // Must match what you configure on the ODrive (see docs for details)

// Teensy 3 and 4 (all versions) - Serial1
// pin 0: RX - connect to ODrive TX
// pin 1: TX - connect to ODrive RX
// See https://www.pjrc.com/teensy/td_uart.html for other options on Teensy
// HardwareSerial& odrive_serial = Serial1;
// int baudrate = 115200; // Must match what you configure on the ODrive (see docs for details)

// Arduino Mega or Due - Serial1
// pin 19: RX - connect to ODrive TX
// pin 18: TX - connect to ODrive RX
// See https://www.arduino.cc/reference/en/language/functions/communication/serial/ for other options
// HardwareSerial& odrive_serial = Serial1;
// int baudrate = 115200; // Must match what you configure on the ODrive (see docs for details)

ODriveUART odrive(odrive_serial);

void setup() {
  odrive_serial.begin(baudrate);

  Serial.begin(115200); // Serial to PC

  delay(10);

  Serial.println("Waiting for ODrive...");
  while (odrive.getState() == AXIS_STATE_UNDEFINED) {
    delay(100);
  }

  Serial.println("found ODrive");

  Serial.print("DC voltage: ");
  Serial.println(odrive.getParameterAsFloat("vbus_voltage"));

  Serial.println("Enabling closed loop control...");
  while (odrive.getState() != AXIS_STATE_CLOSED_LOOP_CONTROL) {
    odrive.clearErrors();
    odrive.setState(AXIS_STATE_CLOSED_LOOP_CONTROL);
    delay(10);
  }

  Serial.println("ODrive running!");
}

void loop() {
  float SINE_PERIOD = 2.0f; // Period of the position command sine wave in seconds

  float t = 0.001 * millis();

  float phase = t * (TWO_PI / SINE_PERIOD);

  odrive.setPosition(
    sin(phase), // position
    cos(phase) * (TWO_PI / SINE_PERIOD) // velocity feedforward (optional)
  );

  ODriveFeedback feedback = odrive.getFeedback();
  Serial.print("pos:");
  Serial.print(feedback.pos);
  Serial.print(", ");
  Serial.print("vel:");
  Serial.print(feedback.vel);
  Serial.println();
}
```

---

## ODriveUART
*From: ODriveUART.h*

Constructs an ODriveUART instance that will communicate over the specified serial port.

### Methods

- `void clearErrors()` — Clears the error status of the ODrive and restarts the brake resistor if it was disabled due to an error.
- `void setPosition(float position)` — Sends a new position setpoint.
- `void setPosition(float position, float velocity_feedforward)` — Sends a new position setpoint with a velocity feedforward term.
- `void setPosition(float position, float velocity_feedforward, float torque_feedforward)` — Sends a new position setpoint with velocity and torque feedforward terms.
- `void setVelocity(float velocity)` — Sends a new velocity setpoint.
- `void setVelocity(float velocity, float torque_feedforward)` — Sends a new velocity setpoint with a torque feedforward term.
- `void setTorque(float torque)` — Sends a new torque setpoint.
- `void trapezoidalMove(float position)` — Puts the ODrive into trapezoidal trajectory mode and sends a new position setpoint.
- `ODriveFeedback getFeedback()` — Requests the latest position and velocity estimates. Returns pos = 0.0 and vel = 0.0 in case of a communication error.
- `String getParameterAsString(const String& path)`
- `void setParameter(const String& path, const String& value)`
- `void setState(ODriveAxisState requested_state)` — Tells the ODrive to change its axis state.
- `ODriveAxisState getState()` — Requests the current axis state from the ODrive. Returns AXIS_STATE_UNDEFINED in case of a communication error.

### Example sketch: SineWaveUART.ino

```cpp
#include <ODriveUART.h>
#include <SoftwareSerial.h>

// Documentation for this example can be found here:
// https://docs.odriverobotics.com/v/latest/guides/arduino-uart-guide.html

////////////////////////////////
// Set up serial pins to the ODrive
////////////////////////////////

// Below are some sample configurations.
// You can comment out the default one and uncomment the one you wish to use.
// You can of course use something different if you like
// Don't forget to also connect ODrive ISOVDD and ISOGND to Arduino 3.3V/5V and GND.

// Arduino without spare serial ports (such as Arduino UNO) have to use software serial.
// Note that this is implemented poorly and can lead to wrong data sent or read.
// pin 8: RX - connect to ODrive TX
// pin 9: TX - connect to ODrive RX
SoftwareSerial odrive_serial(8, 9);
int baudrate = 19200; // Must match what you configure on the ODrive (see docs for details)

// Teensy 3 and 4 (all versions) - Serial1
// pin 0: RX - connect to ODrive TX
// pin 1: TX - connect to ODrive RX
// See https://www.pjrc.com/teensy/td_uart.html for other options on Teensy
// HardwareSerial& odrive_serial = Serial1;
// int baudrate = 115200; // Must match what you configure on the ODrive (see docs for details)

// Arduino Mega or Due - Serial1
// pin 19: RX - connect to ODrive TX
// pin 18: TX - connect to ODrive RX
// See https://www.arduino.cc/reference/en/language/functions/communication/serial/ for other options
// HardwareSerial& odrive_serial = Serial1;
// int baudrate = 115200; // Must match what you configure on the ODrive (see docs for details)

ODriveUART odrive(odrive_serial);

void setup() {
  odrive_serial.begin(baudrate);

  Serial.begin(115200); // Serial to PC

  delay(10);

  Serial.println("Waiting for ODrive...");
  while (odrive.getState() == AXIS_STATE_UNDEFINED) {
    delay(100);
  }

  Serial.println("found ODrive");

  Serial.print("DC voltage: ");
  Serial.println(odrive.getParameterAsFloat("vbus_voltage"));

  Serial.println("Enabling closed loop control...");
  while (odrive.getState() != AXIS_STATE_CLOSED_LOOP_CONTROL) {
    odrive.clearErrors();
    odrive.setState(AXIS_STATE_CLOSED_LOOP_CONTROL);
    delay(10);
  }

  Serial.println("ODrive running!");
}

void loop() {
  float SINE_PERIOD = 2.0f; // Period of the position command sine wave in seconds

  float t = 0.001 * millis();

  float phase = t * (TWO_PI / SINE_PERIOD);

  odrive.setPosition(
    sin(phase), // position
    cos(phase) * (TWO_PI / SINE_PERIOD) // velocity feedforward (optional)
  );

  ODriveFeedback feedback = odrive.getFeedback();
  Serial.print("pos:");
  Serial.print(feedback.pos);
  Serial.print(", ");
  Serial.print("vel:");
  Serial.print(feedback.vel);
  Serial.println();
}
```

---

## OneWire
*From: OneWire.h*

### Methods

- `uint8_t reset(void)`
- `void select(const uint8_t rom[8])`
- `void skip(void)`
- `void write(uint8_t v, uint8_t power = 0)`
- `void write_bytes(const uint8_t *buf, uint16_t count, bool power = 0)`
- `uint8_t read(void)`
- `void read_bytes(uint8_t *buf, uint16_t count)`
- `void write_bit(uint8_t v)`
- `uint8_t read_bit(void)`
- `void depower(void)`
- `void reset_search()`
- `void target_search(uint8_t family_code)`
- `uint8_t search(uint8_t *newAddr)`
- `static uint8_t crc8(const uint8_t *addr, uint8_t len)`
- `static bool check_crc16(const uint8_t* input, uint16_t len, const uint8_t* inverted_crc, uint16_t crc = 0)`
- `static uint16_t crc16(const uint8_t* input, uint16_t len, uint16_t crc = 0)`

---

## PCintPort
*From: PinChangeInt.h*

### Methods

- `static		int8_t attachInterrupt(uint8_t pin, PCIntvoidFuncPtr userFunc, int mode)`
- `static		void detachInterrupt(uint8_t pin)`
- `INLINE_PCINT void PCint()`
- `static void ledsetup(void)`
- `void enable(PCintPin* pin, PCIntvoidFuncPtr userFunc, uint8_t mode)`
- `int8_t addPin(uint8_t arduinoPin,PCIntvoidFuncPtr userFunc, uint8_t mode)`

### Public Variables

- `volatile	uint8_t& portInputReg`
- `static volatile uint8_t curr`
- `static	volatile uint8_t arduinoPin`
- `static volatile	uint8_t pinState`
- `static volatile uint8_t pinmode`
- `static volatile uint8_t s_portRisingPins`
- `static volatile uint8_t s_portFallingPins`
- `static volatile uint8_t s_lastPinView`
- `static volatile uint8_t s_pmask`
- `static volatile char s_PORT`
- `static volatile uint8_t s_changedPins`
- `static volatile uint8_t s_portRisingPins_nCurr`
- `static volatile uint8_t s_portFallingPins_nNCurr`
- `static volatile uint8_t s_currXORlastPinView`
- `volatile uint8_t intrCount`
- `static volatile uint8_t s_count`
- `static volatile uint8_t pcint_multi`
- `static volatile uint8_t PCIFRbug`
- `PCIntvoidFuncPtr PCintFunc`
- `uint8_t mode`
- `uint8_t mask`
- `uint8_t arduinoPin`
- `PCintPin* next`
- `volatile	uint8_t& portPCMask`
- `const		uint8_t PCICRbit`
- `volatile	uint8_t portRisingPins`
- `volatile	uint8_t portFallingPins`
- `volatile uint8_t lastPinView`
- `PCintPin* firstPin`

### Example sketch: PinChangeIntTest2.ino

```cpp
#define PINMODE
#define FLASH
#include <GetPSTR.h>
#include <ByteBuffer.h>
#include <PinChangeInt.h>

// This example demonstrates a configuration of 6 interrupting pins and 3 interrupt functions.
// A variety of interrupting pins have been chosen, so as to test all PORTs on the Arduino.
// The pins are as follows:
#define tPIN1 2  // port D
#define tPIN2 3
#define tPIN3 11 // Port B
#define tPIN4 12
#define tPIN5 A3 // Port C, also can be given as "17"
#define tPIN6 A4 // starts and stops the count

uint8_t pins[6]={ tPIN1, tPIN2, tPIN3, tPIN4, tPIN5, tPIN6 };
uint8_t ports[6]={ 0, 0, 0, 0, 0, 0 };

uint8_t latest_interrupted_pin;
uint8_t interrupt_count[20]={0}; // 20 possible arduino pins
uint8_t port;
uint8_t mode;

ByteBuffer printBuffer(200);
char charArray[16];
char numBuffer[5] = { 0, 0, 0, 0, 0 };
uint8_t printFull=0;

volatile boolean start=0;
volatile boolean initial=true;
long begintime=0;
long now=0;

void uint8ToHexString(char *outString, uint8_t theByte) {
  outString[0]='0'; outString[1]='x';
  uint8_t hinybble=theByte>>4;
  uint8_t lonybble=theByte & 0x0F;
  if (hinybble < 0x0a) outString[2]=hinybble+48;
  else outString[2]=hinybble+55;
  if (lonybble < 0x0a) outString[3]=lonybble+48;
  else outString[3]=lonybble+55;
  outString[4]=0;
}

void uint8ToString(char *outString, uint8_t number) {
  uint8_t hundreds=0;
  uint8_t tens=0;
  uint8_t ones=0;

  while (number >= 100 ) {
    hundreds++;
    number-=100;
  }
  while (number >= 10 ) {
    tens++;
    number-=10;
  }
  ones=number;
  ones+=48;
  if (hundreds > 0) { hundreds+=48; tens+=48; outString[0]=hundreds; outString[1]=tens; outString[2]=ones; outString[3]=0; }
  else if (tens > 0) {  tens+=48; outString[0]=tens; outString[1]=ones; outString[2]=0; }
  else { outString[0]=ones; outString[1]=0; };
}

void showMode() {
  switch (mode) {
  case FALLING:
    printBuffer.putString(getPSTR("-F-"));
  break;
  case RISING:
    printBuffer.putString(getPSTR("+R+"));
  break;
  case CHANGE:
    printBuffer.putString(getPSTR("*C*"));
  break;
  }
}

/*
void quicfunc0() {
  latest_interrupted_pin=PCintPort::arduinoPin;
  mode=PCintPort::pinmode;
  showMode();
  if (start==1) {
    interrupt_count[latest_interrupted_pin]++;
  }
  uint8ToString(numBuffer, latest_interrupted_pin);
  printBuffer.putString((char *) "f0p"); printBuffer.putString(numBuffer); printBuffer.putString((char *) "-P");
  uint8ToString(numBuffer, digitalPinToPort(latest_interrupted_pin));
  printBuffer.putString(numBuffer);
  if (start !=1) printBuffer.putString(getPSTR(" no count"));
  printBuffer.putString((char *) "\n");
};

void quicfunc1() {
  latest_interrupted_pin=PCintPort::arduinoPin;
  mode=PCintPort::pinmode;
  showMode();
  if (start==1) {
    interrupt_count[latest_interrupted_pin]++;
  }
  uint8ToString(numBuffer, latest_interrupted_pin);
  printBuffer.putString(getPSTR("f1p")); printBuffer.putString(numBuffer); printBuffer.putString((char *) "-P");
  uint8ToString(numBuffer, digitalPinToPort(latest_interrupted_pin));
  printBuffer.putString(numBuffer);
  if (start !=1) printBuffer.putString(getPSTR(" (counting off)"));
  printBuffer.putString((char *) "\n");
};
*/

void quicfunc2() {
  //*led_port|=led_mask;
  //*led_port&=not_led_mask; // 2 micros to here (ie, 2 micros used to push registers and call subroutine)
  latest_interrupted_pin=PCintPort::arduinoPin;
  mode=PCintPort::pinmode;
  showMode();
  *led_port|=led_mask; // 73 micros to get here from above.  Used in "Rigol Timing Example"
  *led_port&=not_led_mask;
  //uint8ToString(numBuffer, PCintPort::s_count); printBuffer.putString(numBuffer);
  *led_port|=led_mask; // 73 micros to get here from above.  Second pulse in "Rigol Timing Example"
  *led_port&=not_led_mask;
  printBuffer.putString(getPSTR(" f2: P"));/*
  uint8ToHexString(numBuffer, *portInputRegister(3)); printBuffer.putString(numBuffer);// C port
  printBuffer.putString(getPSTR(" pin:")); uint8ToString(numBuffer, latest_interrupted_pin); printBuffer.putString(numBuffer);
  printBuffer.putString(getPSTR(" c")); uint8ToHexString(numBuffer, PCintPort::curr); printBuffer.putString(numBuffer);
  printBuffer.putString(getPSTR(" l")); uint8ToHexString(numBuffer, PCintPort::s_lastPinView); printBuffer.putString(numBuffer);
  printBuffer.putString(getPSTR(" r")); uint8ToHexString(numBuffer, PCintPort::s_portRisingPins); printBuffer.putString(numBuffer);
  printBuffer.putString(getPSTR(" f")); uint8ToHexString(numBuffer, PCintPort::s_portFallingPins); printBuffer.putString(numBuffer);
  printBuffer.putString(getPSTR(" m")); uint8ToHexString(numBuffer, PCintPort::s_pmask); printBuffer.putString(numBuffer);
  printBuffer.putString(getPSTR(" P")); printBuffer.put(PCintPort::s_PORT); printBuffer.putString("\r\n");
  printBuffer.putString(getPSTR("cp")); uint8ToHexString(numBuffer, PCintPort::s_changedPins); printBuffer.putString(numBuffer);
  printBuffer.putString(getPSTR(" cXORlpv")); uint8ToHexString(numBuffer, PCintPort::s_currXORlastPinView); printBuffer.putString(numBuffer);
  printBuffer.putString(getPSTR(" rp_nCurr")); uint8ToHexString(numBuffer, PCintPort::s_portRisingPins_nCurr); printBuffer.putString(numBuffer);
  printBuffer.putString(getPSTR(" fp_nNCurr")); uint8ToHexString(numBuffer, PCintPort::s_portFallingPins_nNCurr); printBuffer.putString(numBuffer);
  */printBuffer.putString("\r\n");
  if (PCintPort::pcint_multi > 0) {
    printBuffer.putString("MULTI!\n"); PCintPort::pcint_multi=0;
  }
  if (PCintPort::PCIFRbug > 0) { printBuffer.putString("ERROR: BUG- PCIFR should be reset!"); PCintPort::PCIFRbug=0; }
  //s_registers, if it existed, could be used to keep a running queue of the latest interrupts that have
  //been serviced by the PCint(). But generally I don't think it's necessary for debugging at this point (famous last words?)
  /*if (PCintPort::s_count > 2) {
    for (uint8_t i=0; i < PCintPort::s_count; i++) {
      uint8ToHexString(numBuffer, PCintPort::s_registers[i]); printBuffer.putString(numBuffer); printBuffer.putString(" ");
    }
  }
  PCintPort::s_count=0;*/
  /*
  if (start == 1) {
    printBuffer.putString(getPSTR("STOP Count off\n"));
    printBuffer.putString(getPSTR("Intr OFF: (")); uint8ToString(numBuffer, tPIN1), printBuffer.putString(numBuffer);
    printBuffer.putString((char *) " "); uint8ToString(numBuffer, tPIN3), printBuffer.putString(numBuffer);
    printBuffer.putString((char *) " "); uint8ToString(numBuffer, tPIN5), printBuffer.putString(numBuffer);
    printBuffer.putString((char *) ")\n");
    PCintPort::detachInterrupt(tPIN1); PCintPort::detachInterrupt(tPIN3); PCintPort::detachInterrupt(tPIN5);
    start=0;
  } else {
    start=1;
    interrupt_count[latest_interrupted_pin]++;
    printBuffer.putString(getPSTR("START! p"));
    uint8ToString(numBuffer, latest_interrupted_pin);
    printBuffer.putString(numBuffer); printBuffer.putString((char *) "-P");
    // MIKE put the REAL PORT HERE
    uint8ToString(numBuffer, digitalPinToPort(latest_interrupted_pin));
    printBuffer.putString(numBuffer); printBuffer.putString((char *) "\n");
    if (! initial) {
      PCintPort::attachInterrupt(tPIN1, &quicfunc0, FALLING);
      PCintPort::attachInterrupt(tPIN3, &quicfunc0, CHANGE);
      PCintPort::attachInterrupt(tPIN5, &quicfunc1, CHANGE);
    } else {
      initial=false;
    }
  }*/
};

uint8_t i;
char hexBuffer[5];
void setup() {
  int8_t returncode=1;
  Serial.begin(115200);
  Serial.println("Test");
  delay(500);
  for (i=5; i < 6; i++) {
    pinMode(pins[i], INPUT); digitalWrite(pins[i], HIGH);
    ports[i]=digitalPinToPort(pins[i]);
    switch (pins[i]) {
    /*case tPIN1:
        #if PCINT_VERSION > 2100
        returncode=PCintPort::attachInterrupt(pins[i], &quicfunc0, FALLING);
        #else
        PCintPort::attachInterrupt(pins[i], &quicfunc0, FALLING);
        #endif
        Serial.println(getPSTR("FIRST FAILURE OK."));
    break;
    case tPIN3:
        #if PCINT_VERSION > 2100
        returncode=PCintPort::attachInterrupt(pins[i], &quicfunc0, CHANGE);
        #else
        PCintPort::attachInterrupt(pins[i], &quicfunc0, CHANGE);
        #endif
    break;
    case tPIN2:
    case tPIN4:
        #if PCINT_VERSION > 2100
        returncode=PCintPort::attachInterrupt(pins[i], &quicfunc0, RISING);
        #else
        PCintPort::attachInterrupt(pins[i], &quicfunc0, RISING);
        #endif
    break;
    case tPIN5:
        #if PCINT_VERSION > 2100
        returncode=PCintPort::attachInterrupt(pins[i], &quicfunc1, CHANGE);
        #else
        PCintPort::attachInterrupt(pins[i], &quicfunc1, CHANGE);
        #endif
    break;*/
    case tPIN6:
        #if PCINT_VERSION > 2100
        returncode=PCintPort::attachInterrupt(pins[i], &quicfunc2, FALLING);
        #else
        PCintPort::attachInterrupt(pins[i], &quicfunc2, FALLING);
        #endif
    break;
    }
    #if PCINT_VERSION > 2100
    Serial.print(getPSTR("setup(): Interrupt attach "));
    if (returncode != 1) Serial.print(getPSTR("unsuccessful "));
    else       Serial.print(getPSTR("GOOD "));
    Serial.print(pins[i], DEC);
    Serial.print(getPSTR(":pin, code: ")); Serial.println(returncode, DEC);
    #endif
  }
  //Serial.println(printBuffer.getCapacity(), DEC);
  //Serial.println("*---------------------------------------*");
  Serial.print("*---*");
  delay(250);
  begintime=millis();
}

void loop() {
  now=millis();
  uint8_t count;
  char outChar;
  // uint8_t bufsize;
  //if (printBuffer.getSize() != 0) { Serial.print("SZ:"); Serial.println (printBuffer.getSize(), DEC); };
  //bufsize=printBuffer.getSize();
  //if (bufsize > 0) { Serial.print("S:"); Serial.println(bufsize); }
  while ((outChar=(char)printBuffer.get()) != 0) Serial.print(outChar);
  if ((now - begintime) > 1000) {
    Serial.print(".");
    if (printBuffer.checkError()) {
      Serial.println(getPSTR("!Some output lost due to full buffer!"));
    }
    for (i=0; i < 20; i++) {
      if (interrupt_count[i] != 0) {
        count=interrupt_count[i];
        interrupt_count[i]=0;
        Serial.print(getPSTR("Count for pin "));
        if (i < 14) {
          Serial.print("D");
          Serial.print(i, DEC);
        } else {
          Serial.print("A");
          Serial.print(i-14, DEC);
        }
        Serial.print(" is ");
        Serial.println(count, DEC);
      }
    }
    begintime=millis();
  }
}
```

---

## PS737Xpdr
*From: PS737Xpdr.h*

ProSim 737 transponder interface bridging ARINC 429 hardware to ProSim variables.

### Methods

- `void checkAndUpdate(unsigned long rxword)` — Parse an inbound ARINC word from the transponder hardware and update ProSim.
  - `rxword`: The 32-bit ARINC word received from the bus.
- `uint16_t getCode()` — Return the current squawk code.
  - Returns: Four-digit squawk code as a uint16_t (e.g. 7700).
- `bool getAltRep()` — Return the altitude reporting state.
  - Returns: `true` if altitude reporting is active.
- `bool getAltDataSrc()` — Return the altitude data source selection.
  - Returns: `true` if the secondary altitude data source is selected.
- `bool getIdent()` — Return the ident button state.
  - Returns: `true` if IDENT is active.
- `void stbyOffUpdate()` — Apply standby-off state and force retransmission of mode and alt-rep to ProSim.
- `void init()` — Initialise (or re-initialise) state and force transmission of all values to ProSim.

### Public Variables

- `ARINCWord _Word031` — ARINC Label 031 word instance (transponder code word).

---

## PSXACP
*From: PSXACP.h*

Driver for up to 3 x 744 Audio Control Panels connected to PSX.

### Methods

- `void init()` — Configure all ACP bus GPIO and reset internal state.
  - Note: AVR: disables USART0 TX (`UCSR0B`) to free D1 as CLK; sets DDRC for parallel TX (A0–A2) and RX (A3–A5).
- `void updateMicLight(int selectedAcp)` — Update the MIC light output for one ACP from the PSX qCode value.
  - `selectedAcp`: ACP index: ACPL (0), ACPR (1), or ACPC (2).
  - Note: Reads the light number from `qChars[];` -1 = all MIC lights off.
- `void updateCallLight(int inlight)` — Set or clear one CALL light bit from the PSX qCode value.
  - `inlight`: Bit position in the shared 32-bit CALL light word.
- `void updateAcpPower()` — Update the logic power state of all ACPs from the PSX qCode value.
  - Note: Reads a 3-bit mask; sets TLC5940 channels 16–18.
- `void acpComms()` — Execute one full 48-bit ACP communications cycle.
  - Note: AVR: uses direct PORTC/PORTD register access for speed. Sends changed button/selector/volume data to PSX via `client.`
- `void updateSelectLight(int selectedAcp)` — Update the SEL (green line-select) light array for one ACP.
  - `selectedAcp`: ACP index: ACPL (0), ACPR (1), or ACPC (2).
  - Note: Bit 13 is the MD&T test flag — sets TLC5940 channels 4–6.

### Example sketch: ACP_Audio_Control_Panels.ino

```cpp
#include <Arduino.h>
#include <config.h>
//==========================================================================================================

// SimStack / Panel Info
// --------------------------
SIMSTACK_CODE(ACP); // 3 Numbers / Characters ONLY!                     	// Unique on Network.  ** Used for MAC address ** can be letters / numbers
SIMSTACK_DESCRIPTION(3 ACPs);                    	                	  	// Panel Description displayed in Router - AS SHORT AS POSSIBLE

SIMSTACK_IP(192,168,25,122);                                             	// IP address of this SimStack
SERVER_IP(192,168,25,60);                                                	// IP of PSX Server
SERVER_PORT(10748);                                                     	// Port of PSX Server

SIMSTACK_ADDON_INPUT_BOARDS(0);                                        	// Number of INPUT addon boards - 1 to 4.  Do not include Foundation Board!
SIMSTACK_ADDON_OUTPUT_BOARDS(1);                                        	// Number of OUTPUT addon boards - 1 to 7.  Do not include Foundation Board!

// System Switches - Comment out to disable (OFF).
// ----------------------------
#define NOTIFY_VARS												// Default: ON. Send 'notify=' string to server
#define SWITCHES                                       	               // Include Switch code - Either Switches or CBs, not both!
#define LIGHTS                                         	               // Include Lights code

 /********************************************************************************************************
 *  CORE SYSTEM INCLUDES - DO NOT EDIT!                                                                  *
 *********************************************************************************************************
 *                                                                                                       *
 *  This must come AFTER the definitions above as they are referenced in the below                       *
 *  These are CRITICAL and must be included in all instances of code.                                    *
 *                                                                                                       */
 #include <SPI.h>                   // Required for many hardware interfaces                             *
 #include <Ethernet.h>              //                                                                   *
 #include <EthernetClient.h>        //                                                                   *
 #include <EEPROM.h>                //                                                                   *
 #include <utility/w5100.h>         // Improve timeout on the ethernet //CHEWS UP 50 BYTES!!!!!          *
 #include <PSXCommon.h>             // Common functions for almost all PSX Code.                         *
 #include <PSXPower.h>              // Master Dim and Test                                               *
 #include <PSXMCP23S17.h>           //                                                                   *
 #include <PSXSwitch.h>             //                                                                   *
 #include <PSXInput.h>              //                                                                   *
 #include <PSXOutput.h>             //                                                                   *
 #include <Tlc5940.h>               //                                                                   *

 /*******************************************************************************************************/
#include <PSXACP.h>

QS_VAR_ARRAY {&MdtVoltages,&LtVoltages};
QI_VAR_ARRAY {&AcpPwrBits,&ReceiverSelL,&MicSelectL,&CallFrVhfL,&MicSelectR,&MicSelectC,&ReceiverSelR,&ReceiverSelC,&CallFrVhfC,&CallFrVhfR,
              &CallFrIntph,&CallFrCabin,&CallFrHfL,&CallFrHfR};
QH_VAR_ARRAY {&LtIndTest};

//==========================================================================================================
// INPUTS AND OUTPUTS
//==========================================================================================================

//  INPUTS - Digital - Switches, Encoders etc
// ---------------------------------------------------------------------------------------------------------

//  INPUTS - Digital - Switches, Encoders etc
// ---------------------------------------------------------------------------------------------------------
PSXSwitch Inputs[]= {                                                      // Array to hold all inputs - index in array is input pin
        PSXSwitch(SIMPLE,&SwitchesAudioL,BOTH,26,-1),                 	// ACP L PTT - need to send -1 when released
        PSXSwitch(SIMPLE,&SwitchesAudioL,BOTH,27,-1),                      // ACP L INT
        PSXSwitch(SIMPLE,&SwitchesAudioR,BOTH,26,-1),                      // ACP R PTT
        PSXSwitch(SIMPLE,&SwitchesAudioR,BOTH,27,-1),                      // ACP R INT
        PSXSwitch(SIMPLE,&SwitchesAudioC,BOTH,26,-1),                      // ACP C PTT
        PSXSwitch(SIMPLE,&SwitchesAudioC,BOTH,27,-1)                       // ACP C INT
};

//  OUTPUTS - Lights etc
// ---------------------------------------------------------------------------------------------------------

SET_OUTPUT_DEFAULTS();

//Common are first to simplify variation and indexing
PSXOutput Outputs[] = {
	PSXOutput(BACKLIGHT,gDivAislePnlT951),                                // Backlight CP
	PSXOutput(BACKLIGHT,gDivAislePnlT951),                                // Backlight FO
	PSXOutput(BACKLIGHT,gDivAislePnlT951),                                // Backlight OB
	PSXOutput(BLANKOUT,gDivAislePnlT951),                                 // BLANK

	PSXOutput(GENERAL_OUT,dimRelayK2a),                                   // MDT GND CP
	PSXOutput(GENERAL_OUT,dimRelayK2a),                                   // MDT GND FO
	PSXOutput(GENERAL_OUT,dimRelayK2a),                                   // MDT GND OB
	PSXOutput(GENERAL_OUT,nonDimC358),                               	// 12 / 28V Supply Relay

	PSXOutput(GENERAL_OUT,dimRelayK2a),                                   // Logic Power CP
	PSXOutput(GENERAL_OUT,dimRelayK2a),                                   // Logic Power FO
	PSXOutput(GENERAL_OUT,dimRelayK2a),                                   // Logic Power OB
	PSXOutput(BLANKOUT,gDivAislePnlT951),                                 // BLANK

	PSXOutput(GENERAL_OUT,dimRelayK2a),                                   // MDT Power CP - type BINOUT if mdt >100 sets ON
	PSXOutput(GENERAL_OUT,dimRelayK2b),                                   // MDT Power FO - if mdt >100 sets ON
	PSXOutput(GENERAL_OUT,dimRelayK8b)                                    // MDT Power OB - if mdt >100 sets ON
};

PSXACP myACPs=PSXACP(4);

SSTimer acpTimer(5);

uint16_t fram=0;
uint16_t oldfram=0;

//==========================================================================================================
//  SETUP - Runs once - intialises all items
//==========================================================================================================
void setup() {
	SETUP_INIT();
	SETUP_NOTIFY();
	myACPs.init();
	SETUP_SWITCH_INPUTS();                                                // Setup Digital Switches and Arrays
	SETUP_DIGITAL_OUTPUTS();                                             	// Setup Digital Outputs and Arrays
	SETUP_NETWORKING();                                                   // Start PSX Ethernet client
	SETUP_WATCHDOG();                                                     // Enable watchdog timer to catch 'Hang'
}

//==========================================================================================================
//  MAIN LOOP - Loops continuously
//==========================================================================================================
void loop(){
	if (dataAvailable){                                                   		// Flag - We have  Ethernet data - lets process!

	fram=freeRam();
	if(fram!=oldfram){
		oldfram=fram;
		client.print("R ");
		client.println(fram);
	}
		CHECK_SYSTEM_COMMANDS {                                                	// Check for system commands and process (e.g. load1,2,3, id etc)
			UPDATE_SYSTEM();                                                     	// Action any commands
			if(loadComplete){
				if(mDT.getvoltage(dimRelayK2a)>10){Tlc.set(20,4095);} else{Tlc.set(20,0);}  	// Light Power ACP
				if(mDT.getvoltage(dimRelayK2b)>10){Tlc.set(21,4095);} else{Tlc.set(21,0);}		// Light Power ACP
				if(mDT.getvoltage(dimRelayK8b)>10){Tlc.set(22,4095);} else{Tlc.set(22,0);}		// Light Power ACP
				updateLightFlag=true;
			}
			CHECK_SIT_LOAD();
			ONLOAD_RESET_DIGITAL();
		}

		CHECK_QS {    		                                           			// if a Qs received, process
			CHECK_LIGHT_VOLTAGES {UPDATE_LIGHTS();}
			CHECK_DIMTEST_VOLTAGES {
				UPDATE_DIMTEST();
				// Now manually open or close the light power supplies if the busses are powered
				if(mDT.getvoltage(dimRelayK2a)>10){
					Tlc.set(20,4095);
					// Check the left bus power - if <500, trip relay to trigger dim
					if(mDT.getvoltage(dimRelayK2a)<500){
						MANUAL_SET_OUTPUT(7,4095);
					} else {
						MANUAL_SET_OUTPUT(7,0);
					}
				} else {
					Tlc.set(20,0);
				}		// Light Power ACP
				if(mDT.getvoltage(dimRelayK2b)>10){Tlc.set(21,4095);} else{Tlc.set(21,0);}		// Light Power ACP
				if(mDT.getvoltage(dimRelayK8b)>10){Tlc.set(22,4095);} else{Tlc.set(22,0);}		// Light Power ACP
				updateLightFlag=true;
			}
		}

		CHECK_QI {                                                             	// if a Qi received, process
			if(qIndex==AcpPwrBits){myACPs.updateAcpPower();}					// Updates the logic power
			else if(qIndex==MicSelectL){myACPs.updateMicLight(ACPL);}
			else if(qIndex==ReceiverSelL){myACPs.updateSelectLight(ACPL);}		// also sets the M_T discrete Bit
			else if(qIndex==MicSelectR){myACPs.updateMicLight(ACPR);}
			else if(qIndex==ReceiverSelR){myACPs.updateSelectLight(ACPR);}		// also sets the M_T discrete Bit
			else if(qIndex==MicSelectC){myACPs.updateMicLight(ACPC);}
			else if(qIndex==ReceiverSelC){myACPs.updateSelectLight(ACPC);}		// also sets the M_T discrete Bit
			else if(qIndex==CallFrVhfL){myACPs.updateCallLight(1);}
			else if(qIndex==CallFrVhfC){myACPs.updateCallLight(2);}
			else if(qIndex==CallFrVhfR){myACPs.updateCallLight(3);}
			else if(qIndex==CallFrIntph){myACPs.updateCallLight(4);}
			else if(qIndex==CallFrCabin){myACPs.updateCallLight(5);}
			else if(qIndex==CallFrHfL){myACPs.updateCallLight(7);}
			else if(qIndex==CallFrHfR){myACPs.updateCallLight(8);}
		}

		CHECK_QH {                                                              	// if a Qh received, process
		/**
		 * if dim switch, set relay to dim
		 */

			if(qIndex==LtIndTest){
			 	if(atoi(qChars)<0){
			 		MANUAL_SET_OUTPUT(7,4095);							// dim selected, set relay
			 	} else {
			 		MANUAL_SET_OUTPUT(7,0);								// dim not selected
			 	}
			}
		}

		CHECK_ADDON_COMMANDS();                                                  	// Process any "addon=" commands - do after Q codes for speed.
		CLEANUP_NETWORK_DATA();                                                 	// Resets Ethernet, cleaning up any recieved data
	}

	CHECK_DIGITAL_INPUTS();                                                    	// Checks for interrupts on switches and encoders and action
	UPDATE_DIGITAL_OUTPUTS();                                                 		// if outputs (Lights etc) require updating, sends update

	if(acpTimer.expired()){
		CHECK_AND_UPDATE_ACPS(myACPs);
		acpTimer.reset();
	}
	CHECK_FOR_NETWORK_DATA();      			                     		 	// GET NEXT ETHERNET STREAM
	RESET_WATCHDOG();                                                          	// Pat the WatchDog
}
```

---

## PSXAnalog
*From: PSXAnalog.h*

Analog input object for one hardware input channel connected to PSX.

### Methods

- `int getQcode()` — Return the PSX qCode for this input.
  - Returns: The uint16_t qCode value (dereferenced from the pointer).
- `int getQvalue()` — Return the last value sent to PSX (not the raw hardware value).
  - Returns: Cached converted value from the most recent `update()` call.
- `int getIndex()` — Return the hardware pin or MUX channel index for this input.
  - Returns: Pin number or array index.
- `const char* update(long var)` — Process a raw hardware value and return a formatted PSX string.
  - `var`: Raw hardware analog value (0–1023 for 10-bit ADC; must be long).
  - Returns: Pointer to a static internal buffer containing the PSX command string (e.g. "Qh42=512"), or "-1" if no transmission is needed (array-type inputs that update `PSXArray` directly).
  - Note: The returned pointer is to a shared static buffer — copy the string before calling `update()` again.
- `long lastUpdateTime()` — Return the last time this input was sampled.
  - Returns: Timestamp in milliseconds (from `millis()).`

### Example sketch: GLL_GlareL.ino

```cpp
#include <Arduino.h>
#include <config.h>
//==========================================================================================================

// SimStack / Panel Info
// --------------------------
SIMSTACK_CODE(GLL); // 3 Numbers / Characters ONLY!                   // Unique on Network.  ** Used for MAC address ** can be letters / numbers
SIMSTACK_DESCRIPTION(GLARE LEFT);                    	    			// Panel Description displayed in Router - AS SHORT AS POSSIBLE

SIMSTACK_IP(192,168,25,111);                                		// IP address of this SimStack
SERVER_IP(192,168,25,60);                                   		// IP of PSX Server
SERVER_PORT(10748);                                         		// Port of PSX Server

SIMSTACK_ADDON_INPUT_BOARDS(0);                         			// Number of INPUT addon boards - 1 to 4.  Do not include Foundation Board!
SIMSTACK_ADDON_OUTPUT_BOARDS(0);                            		// Number of OUTPUT addon boards - 1 to 7.  Do not include Foundation Board!

#define SWITCHES                                       		     // Include Switch code - Either Switches or CBs, not both!
#define LIGHTS                                         	 	     // Include Lights code
//#define HARD_RESET_D6
#define NOTIFY_VARS
#define ANALOG

 /********************************************************************************************************
 *  CORE SYSTEM INCLUDES - DO NOT EDIT!                                                                  *
 *********************************************************************************************************
 *                                                                                                       *
 *  This must come AFTER the definitions above as they are referenced in the below                       *
 *  These are CRITICAL and must be included in all instances of code.                                    *
 *                                                                                                       */
 #include <SPI.h>                   // Required for many hardware interfaces                             *
 #include <Ethernet.h>              //                                                                   *
 #include <EthernetClient.h>        //                                                                   *
 #include <EEPROM.h>		      //														*
 #include <utility/w5100.h>         // Improve timeout on the ethernet //CHEWS UP 50 BYTES!!!!!          *
 #include <PSXCommon.h>             // Common functions for almost all PSX Code.                         *
 #include <PSXPower.h>              // Master Dim and Test                                               *
 #include <PSXMCP23S17.h>           //                                                                   *
 #include <PSXSwitch.h>             //                                                                   *
 #include <PSXAnalog.h>             //                                                                   *
 #include <PSXArray.h>              //                                                                   *
 #include <PSXInput.h>              //                                                                   *
 #include <PSXOutput.h>             //                                                                   *
 #include <Tlc5940.h>               //                                                                   *
 /*******************************************************************************************************/

QS_VAR_ARRAY {&MdtVoltages,&LtVoltages};
QI_VAR_ARRAY {&PowerBits};
QH_VAR_ARRAY {&MastWarnCp};

#include <AT328Temp.h>

//==========================================================================================================
// INPUTS AND OUTPUTS
//==========================================================================================================

//  INPUTS - Digital - Switches, Encoders etc
// ---------------------------------------------------------------------------------------------------------

PSXSwitch Inputs[]= {                         		// Array to hold all inputs - index in array is input pin
	PSXSwitch(BIG,&MastWarnCp,BOTH,1,0),			// Foundation Pin 1 - CAPT MASTER CAUTION
	PSXSwitch(SIMPLE,&LcpPttCp,BOTH,1,0)			// Foundation Pin 2 - CAP PTT
};

//  INPUTS - ANALOG - Onboard
// ---------------------------------------------------------------------------------------------------------

PSXAnalog onboardAnalog0(SCREEN,0,&LcpOutbdCp);	// Analog pin 0, CAPT OUTBOARD
PSXAnalog onboardAnalog1(SCREEN,1,&LcpNdCp);		// Analog pin 1, CAPT INBD WXR
PSXAnalog onboardAnalog2(SCREEN,2,&LcpWxrCp); 	// Analog pin 2, CAPT INBD ND
PSXAnalog onboardAnalog3(LIGHT,3,&LcpPanelCp); 	// Analog pin 3, CAPT INBD ND
PSXAnalog onboardAnalog4(LIGHT,4,&LcpFloodCp); 	// Analog pin 5, CAPT INBD ND

//  OUTPUTS - Lights etc
// ---------------------------------------------------------------------------------------------------------

//SET_OUTPUT_DEFAULTS();
const int ind_Min=0;
const int ind_Max=4095;
const int lamp_Min=0;
const int lamp_Max=4095;
const int backlight_Min=0;
const int backlight_Max=4095;
const int commonwhite_Min=0;
const int commonwhite_Max=4095;

PSXOutput Outputs[] = {							// Create array of outputs - index=pin
	PSXOutput(BMSUPLEFT,&MastWarnCp,nonDimC358),		// Foundation Output 1 - Captain Master WARNING
	PSXOutput(BMSLOWRIGHT,&MastWarnCp,dimRelayK2b),	// Foundation Output 2 - Captain Master CAUTION
	PSXOutput(LAMP,&LcpMapCp,mapLightL),				// Foundation Output 3 - CAPT Map Light - TO LIGHT
	PSXOutput(GENERAL_OUT,gT77),					// Foundation Output 4 - DC MAIN POWER  CAPT CLK  - set by PowerBit
	PSXOutput(BACKLIGHT,gR7736),					// Foundation Output 5 - CAPT Glare Panel
	PSXOutput(BACKLIGHT,mainFloodL),				// Foundation Output 6 - Left & Centre Main Instrumetn Flood
	PSXOutput(BACKLIGHT,gT961),					// Foundation Output 7 - Glareshield Flood
	PSXOutput(BACKLIGHT,gT77)						// Foundation Output 8 - CAPT Clock Backlight
};

int loopcount=0;

AT328Temp myTemp = AT328Temp();

//==========================================================================================================
//  SETUP - Runs once - intialises all items
//==========================================================================================================
void setup() {
	//Serial.begin(115200);
	SETUP_INIT();                                                            // Essential - stop watchdog, begin SPI
	SETUP_NOTIFY();
	SETUP_SWITCH_INPUTS();                                                   // Setup Digital Switches and Arrays
	SETUP_ANALOG_INPUTS();
	analog_AntiJitter=48;
	SETUP_DIGITAL_OUTPUTS();                                                 // Setup Digital Outputs and Arrays
	SETUP_NETWORKING();                                                      // Start PSX Ethernet client
	SETUP_WATCHDOG();                                                        // Enable watchdog timer to catch 'Hang'
}

//==========================================================================================================
//  MAIN LOOP - Loops continuously
//==========================================================================================================
void loop(){

	if (dataAvailable){                                                      	// Flag - We have  Ethernet data - lets process!

		CHECK_SYSTEM_COMMANDS {                                               // Check for system commands and process (e.g. load1,2,3, id etc)
	     	UPDATE_SYSTEM();                                                 // Action any commands
	      		if(loadComplete){									// Force output from map light on, control by physical dimmer only.
	      			client.println(F("Qh91=1"));						// we still have
	      			client.println(F("Qh90=4713"));
	      	}
	      	CHECK_SIT_LOAD();                                                // If situation load just completed, initialise switch states
	    	}

	    	CHECK_QS {    		                                             	// if a Qs received, process
			CHECK_LIGHT_VOLTAGES {UPDATE_LIGHTS();}
			CHECK_DIMTEST_VOLTAGES {UPDATE_DIMTEST();}
	    	}

	    	CHECK_QI {                                                       	// if a Qi received, process
			if(qIndex==PowerBits){									// check the Power bits to power the clock displays
				if((atoi(qChars) & 0x01)==1){
					MANUAL_SET_OUTPUT(3,4095);
				} else {
					MANUAL_SET_OUTPUT(3,0);
				}
			}
	    	}

	    	CHECK_QH {                                                           	// if a Qh received, process
			CHECK_DIMTEST_SWITCH {UPDATE_DIMTEST_SWITCH();}                	// If Indicator Dim / Test changes, action - must be first in check

	       	else if(qIndex==MastWarnCp){
	         		UPDATE_OUTPUT(0);
	         		UPDATE_OUTPUT(1);
	       	}
	    	}

	    	CHECK_ADDON_COMMANDS();                                          	// Process any "addon=" commands - do after Q codes for speed.
	    	CLEANUP_NETWORK_DATA();                                          	// Resets Ethernet, cleaning up any recieved data
    	}

	// loop through Nalogs
	if(loopcount==0){
		CHECK_ANALOG_INPUT(onboardAnalog0);
  	} else if(loopcount==4){
		CHECK_ANALOG_INPUT(onboardAnalog1);
  	} else if(loopcount==8){
  		CHECK_ANALOG_INPUT(onboardAnalog2);
	} else if(loopcount==12){
		CHECK_ANALOG_INPUT(onboardAnalog3);
	} else if(loopcount==16){
		CHECK_ANALOG_INPUT(onboardAnalog4);
	}
	loopcount++;
	if(loopcount>16){loopcount=0;}

  	//INPUTS
  	CHECK_DIGITAL_INPUTS();                                             		// Checks for interrupts on switches and encoders and action
  	//CHECK_DEBOUNCE();

  	//OUTPUTS
  	UPDATE_DIGITAL_OUTPUTS();                                                	// if outputs (Lights etc) require updating, sends update

	myTemp.checkAndSendTemp();

  	//SYSTEM
  	CHECK_FOR_NETWORK_DATA();      			                    		// GET NEXT ETHERNET STREAM
  	RESET_WATCHDOG();                                                     	// Pat the WatchDog
}
```

---

## PSXAnalogACP
*From: PSXAnalogACP.h*

Volume-knob array for one B/E 744 Audio Control Panel.

### Methods

- `int getQcode()` — Return the PSX qCode for this ACP.
  - Returns: The uint16_t qCode value (dereferenced from the pointer).
- `int getVol(int index)` — Return the cached volume value for one knob.
  - `index`: Knob index 0–12.
  - Returns: Volume value 0–100.
- `void updateVol(byte index, int val)` — Update one volume knob value if it has changed.
  - `index`: Knob index 0–12.
  - `val`: New value (0–100).
  - Note: Sets `changedFlag` if the value differs from the cached value.
- `const char* getVolString()` — Assemble and return the PSX volume string for all 13 knobs.
  - Returns: Pointer to an internal static buffer containing "Qh<code>=v0;v1;...;v12" (no trailing semicolon).
  - Note: Resets `changedFlag` to false.

### Public Variables

- `bool changedFlag` — true when one or more volume values have changed since last `getVolString()`

---

## PSXArray
*From: PSXArray.h*

Small fixed-capacity (4-element) array for PSX Q-variable transmission.

### Methods

- `void setElement(int index, int16_t value)` — Set the value at the given array index.
- `int16_t getElement(int index)` — Get the value at the given array index.
- `byte getSize()` — Get the number of elements in the array.
- `const char* outputArray(bool zero=false, char delim=';')` — Format and return the array as a string for sending to PSX.

### Public Variables

- `bool updateFlag` — Set when any element has been modified since last `outputArray()` call.

### Example sketch: LTS_LightPanel.ino

```cpp
#include <Arduino.h>
#include <config.h>
//==========================================================================================================

// SimStack / Panel Info
// --------------------------
SIMSTACK_CODE(LTS); // 3 Numbers / Characters ONLY!                   // Unique on Network.  ** Used for MAC address ** can be letters / numbers
SIMSTACK_DESCRIPTION(OVHD Light Panel);	                   	        	// Panel Description displayed in Router - AS SHORT AS POSSIBLE

SIMSTACK_IP(192,168,25,143);                                		// IP address of this SimStack
SERVER_IP(192,168,25,60);                                   		// IP of PSX Server
SERVER_PORT(10748);                                         		// Port of PSX Server

SIMSTACK_ADDON_INPUT_BOARDS(0);                         			// Number of INPUT addon boards - 1 to 4.  Do not include Foundation Board!
SIMSTACK_ADDON_OUTPUT_BOARDS(0);                            		// Number of OUTPUT addon boards - 1 to 7.  Do not include Foundation Board!

#define SWITCHES                                       		     // Include Switch code - Either Switches or CBs, not both!
#define LIGHTS                                         	 	     // Include Lights code
#define DEBOUNCE
#define HARD_RESET_D6
#define NOTIFY_VARS
#define ANALOG

 /********************************************************************************************************
 *  CORE SYSTEM INCLUDES - DO NOT EDIT!                                                                  *
 *********************************************************************************************************
 *                                                                                                       *
 *  This must come AFTER the definitions above as they are referenced in the below                       *
 *  These are CRITICAL and must be included in all instances of code.                                    *
 *                                                                                                       */
 #include <SPI.h>                   // Required for many hardware interfaces                             *
 #include <Ethernet.h>              //                                                                   *
 #include <EthernetClient.h>        //                                                                   *
 #include <EEPROM.h>		      //														*
 #include <utility/w5100.h>         // Improve timeout on the ethernet //CHEWS UP 50 BYTES!!!!!          *
 #include <PSXCommon.h>             // Common functions for almost all PSX Code.                         *
 #include <PSXPower.h>              // Master Dim and Test                                               *
 #include <PSXMCP23S17.h>           //                                                                   *
 #include <PSXSwitch.h>             //                                                                   *
 #include <PSXAnalog.h>             //                                                                   *
 #include <PSXArray.h>              //                                                                   *
 #include <PSXInput.h>              //                                                                   *
 #include <PSXOutput.h>             //                                                                   *
 #include <Tlc5940.h>               //                                                                   *
 /*******************************************************************************************************/

QS_VAR_ARRAY {&MdtVoltages,&LtVoltages};
QI_VAR_ARRAY {};
QH_VAR_ARRAY {&LtIndTest};

//==========================================================================================================
// INPUTS AND OUTPUTS
//==========================================================================================================

//  INPUTS - Digital - Switches, Encoders etc
// ---------------------------------------------------------------------------------------------------------

PSXSwitch Inputs[]= {								// Array to hold all inputs - index in array is input pin
    PSXSwitch(SIMPLE,&LtStorm,BOTH,1,0),				// Foundation Pin 1 - Beacon 1
    PSXSwitch(SIMPLE,&LtLandOubL,BOTH,1,0),				// Foundation Pin 2 - Landing Light LEFT OUTBOARD
    PSXSwitch(SIMPLE,&LtLandOubR,BOTH,1,0),				// Foundation Pin 3 - Landing Light RIGHT OUTBOARD
    PSXSwitch(SIMPLE,&LtLandInbL,BOTH,1,0),				// Foundation Pin 4 - Landing Light RIGHT INBOARD
    PSXSwitch(SIMPLE,&LtLandInbR,BOTH,1,0),				// Foundation Pin 5 - Landing Light LEFT INBOARD
    PSXSwitch(SIMPLE,&LtRwyTurnL,BOTH,1,0),				// Foundation Pin 6 - Runway Turn-off KEFT
    PSXSwitch(SIMPLE,&LtRwyTurnR,BOTH,1,0),				// Foundation Pin 7 - Runway Turn-off RIGHT
    PSXSwitch(SIMPLE,&LtTaxi,BOTH,1,0),					// Foundation Pin 8 - Taxi Light
    PSXSwitch(SIMPLE,&LtBeacon,BOTH,-1,0),				// Foundation Pin 9 - Beacon BOTH
    PSXSwitch(SIMPLE,&LtBeacon,BOTH,1,0),				// Foundation Pin 10 - Beacon LWR
    PSXSwitch(SIMPLE,&LtNav,BOTH,1,0),					// Foundation Pin 11 - Nav Light
    PSXSwitch(SIMPLE,&LtStrobe,BOTH,1,0),				// Foundation Pin 12 - Strobe Light
    PSXSwitch(SIMPLE,&LtWing,BOTH,1,0),					// Foundation Pin 13 - Wing Light
    PSXSwitch(SIMPLE,&LtLogo,BOTH,1,0),					// Foundation Pin 14 - Logo Light
    PSXSwitch(SIMPLE,&LtIndTest,BOTH,-1,0),				// Foundation Pin 15 - AP Disc
    PSXSwitch(SIMPLE,&LtIndTest,BOTH,1,0)				// Foundation Pin 16 - AP Disc
};

//  INPUTS - ANALOG - Onboard
// ---------------------------------------------------------------------------------------------------------

	PSXAnalog onboardAnalog0(LIGHT,0,&LtOvhd); 			// Analog pin 0, OVHD DIMMER
	PSXAnalog onboardAnalog1(LIGHT,1,&LtGlrshPanel); 		// Analog pin 1, GLARESHIELD OUTER
	PSXAnalog onboardAnalog2(LIGHT,2,&LtGlrshFlood); 		// Analog pin 2, GLARESHIELD INNER
	PSXAnalog onboardAnalog3(LIGHT,3,&LtDome); 			// Analog pin 3, DOME LIGHT
	PSXAnalog onboardAnalog4(LIGHT,4,&LtAislePanel); 		// Analog pin 4, AISLE INNER
	PSXAnalog onboardAnalog5(LIGHT,5,&LtAisleFlood); 		// Analog pin 5, AISLE OUTER

//  OUTPUTS - Lights etc
// ---------------------------------------------------------------------------------------------------------

SET_OUTPUT_DEFAULTS();

PSXOutput Outputs[] = {                                    	// Create array of outputs - index=pin
	PSXOutput(BACKLIGHT,gR8098ab),					//Foundation Output 1 - LH Lighting Backlight
	PSXOutput(BACKLIGHT,gT40),						//Foundation Output 2 - CTR Lighting Backlight
	PSXOutput(BACKLIGHT,gR8098ab)						//Foundation Output 3 - RH Lighting Backlight
};

//==========================================================================================================
//  SETUP - Runs once - intialises all items
//==========================================================================================================
void setup() {
  SETUP_INIT();                                                             // Essential - stop watchdog, begin SPI
  SETUP_NOTIFY();
  SETUP_SWITCH_INPUTS();                                                    // Setup Digital Switches and Arrays
  SETUP_ANALOG_INPUTS();
  analog_AntiJitter=192;
  SETUP_DIGITAL_OUTPUTS();                                                  // Setup Digital Outputs and Arrays
  SETUP_NETWORKING();                                                       // Start PSX Ethernet client
  SETUP_WATCHDOG();                                                         // Enable watchdog timer to catch 'Hang'
}

//==========================================================================================================
//  MAIN LOOP - Loops continuously
//==========================================================================================================
void loop(){
  if (dataAvailable){                                                      // Flag - We have  Ethernet data - lets process!

    CHECK_SYSTEM_COMMANDS {                                                // Check for system commands and process (e.g. load1,2,3, id etc)
      UPDATE_SYSTEM();                                                     // Action any commands
      CHECK_SIT_LOAD();                                                    // If situation load just completed, initialise switch states
      //Other
    }

    CHECK_QS {    		                                             	// if a Qs received, process
      CHECK_LIGHT_VOLTAGES {UPDATE_LIGHTS();}
      CHECK_DIMTEST_VOLTAGES {UPDATE_DIMTEST();}
    }

    CHECK_QI {                                                       		// if a Qi received, process
    }

    CHECK_QH {                                                           	// if a Qh received, process
       CHECK_DIMTEST_SWITCH {UPDATE_DIMTEST_SWITCH();}                	// If Indicator Dim / Test changes, action - must be first in check
    }

    CHECK_ADDON_COMMANDS();                                          		// Process any "addon=" commands - do after Q codes for speed.
    CLEANUP_NETWORK_DATA();                                          		// Resets Ethernet, cleaning up any recieved data
  }
	CHECK_ANALOG_INPUT(onboardAnalog0);
	CHECK_ANALOG_INPUT(onboardAnalog1);
	CHECK_ANALOG_INPUT(onboardAnalog2);
	CHECK_ANALOG_INPUT(onboardAnalog3);
	CHECK_ANALOG_INPUT(onboardAnalog4);
	CHECK_ANALOG_INPUT(onboardAnalog5);

  //INPUTS
  CHECK_DIGITAL_INPUTS();                                             	// Checks for interrupts on switches and encoders and action
  CHECK_DEBOUNCE();

  //OUTPUTS
  UPDATE_DIGITAL_OUTPUTS();                                                // if outputs (Lights etc) require updating, sends update

  //SYSTEM
  CHECK_FOR_NETWORK_DATA();      			                    		// GET NEXT ETHERNET STREAM
  RESET_WATCHDOG();                                                     	// Pat the WatchDog
}

void checkAisle(){
	if(ANALOG_CHANGED(onboardAnalog4)!=9999){
	long outnum=onboardAnalog4.getQvalue();

	String outstring="Qh";
	outstring+=LtAislePanel;
	outstring+="=";

	outnum=outnum/10;
	if (outnum>90){ outnum=100;}
	if(outnum<10){ outnum=0;}
	outnum=outnum*4713/100;
	if(outnum>4000){outnum=4713;}
	if(outnum<800){outnum=0;}

	client.print(outstring);
	client.println(outnum);

	//work out range
	}
}
```

---

## PSXArrayBig
*From: PSXArrayBig.h*

Large fixed-capacity (16-element) array for PSX Q-variable transmission.

### Methods

- `void setElement(int index, int16_t value)` — Set the value at the given array index.
- `uint16_t getElement(int index)` — Get the value at the given array index.
- `byte getSize()` — Get the number of elements in the array.
- `const char* outputArray(bool zero)` — Format and return the array as a string for sending to PSX.

### Public Variables

- `bool updateFlag` — Set when any element has been modified since last `outputArray()` call.

---

## PSXCB
*From: PSXCB.h*

One row of circuit breakers, encoded as a PSX Q-protocol string.

### Methods

- `int getQCode()` — Return the Q-code for this CB row.
  - Returns: PSX Q-code integer (dereferenced value of `_qcode).`
- `uint16_t getCBState()` — Return the cached 16-bit CB state word.
  - Returns: 16-bit word: bit `i` set → breaker `i` open (popped), bit `i` clear → breaker `i` closed (in).
- `const char* getString(uint16_t state)` — Update state and return the formatted PSX CB string.
  - `state`: 16-bit word: bit set = CB open (popped), bit clear = CB closed (in).
  - Returns: Pointer to a `static` internal buffer holding
  - Note: Calls `updateCBState()` internally; the ASCII string is only rebuilt when `state` differs from the cached value.
- `void updateCBState(uint16_t infeed)` — Update the internal CB state and rebuild the ASCII string.
  - `infeed`: 16-bit word from the input chip (1 = open, 0 = closed per bit; LSB = first breaker in the row).
  - Note: No-op if `infeed` matches the cached state. Bit 0 maps to the first breaker position (leftmost in the PSX string).

### Public Variables

- `*               per bit` — Update the internal CB state and rebuild the ASCII string.

### Example sketch: cb_state.ino

```cpp
#include <PSXCB.h>

/** PSX Q-code for the P65A CB row (used in the getString() prefix). */
uint16_t qcode = 58;

/** One row of 13 circuit breakers. */
PSXCB cb(&qcode, 13);

void setup()
{
    Serial.begin(9600);
}

void loop()
{
    /* Alternate between CB 7 open (bit 6) and all closed. */
    static bool toggle = false;
    uint16_t state = toggle ? 0x0040u : 0x0000u;
    toggle = !toggle;

    Serial.println(cb.getString(state));
    delay(1000);
}
```

---

## PSXDrive
*From: PSXDrive.h*

Drives servo, stepper, PWM, and resolver gauge outputs from PSX Q-code data.

### Methods

- `int getPosition()` — Return the current hardware position.
  - Returns: Last applied output position (in steps for steppers; degrees for servos).
- `void init()` — Initialize the hardware interface.
  - Note: For SERVO types, calls startServo(). On AVR, startServo() routes the servo signal to a child ProMini via SPI — no Servo object is allocated locally. For stepper types, configures output pins via pinMode().
- `bool getMode()` — Return the current auto/manual mode flag.
  - Returns: `true` when in manual mode (OUTFLOW gauge only).
- `void setTarget(int target)` — Set the target position from a PSX Q-value.
  - `target`: Raw Q-value received from PSX (scaled internally to hardware range).
- `void setMode(byte state)` — Set the auto/manual mode (OUTFLOW gauge only).
  - `state`: 0 = auto (PSX drives position), non-zero = manual.
- `void setRate(int rate)` — Set the slew rate for step-limited movement.
  - `rate`: Maximum position change per checkAndUpdate() call.
  - Note: Used by OUTFLOW gauge to limit valve movement speed.
- `void checkAndUpdate(bool flag=false)` — Check the current target against the hardware position and update if needed.
  - `flag`: If `true,` force an update even if no Q-value change detected.
  - Note: Called once per main loop. Drives steppers one step toward target per call; sets servo position or PWM duty directly.
- `byte getPin()` — Return the primary output pin number.
  - Returns: Arduino pin number (or TLC channel for TLC_STEPPER types).
- `void startServo()` — Signal the servo subsystem to attach to `_pin.`
  - Note: AVR: transmits the servo command to a child ProMini over SPI; no local Servo object is allocated. STM32: allocates a Servo object on the heap and attaches it to `_pin` via the Servo library.

### Example sketch: PRS_Press.ino

```cpp
#include <Arduino.h>
#include <config.h>
//==========================================================================================================

// SimStack / Panel Info
// --------------------------
SIMSTACK_CODE(PRS); // 3 Numbers / Characters ONLY!                   // Unique on Network.  ** Used for MAC address ** can be letters / numbers
SIMSTACK_DESCRIPTION(OVHD Press and ELT);           	        		// Panel Description displayed in Router - AS SHORT AS POSSIBLE

SIMSTACK_IP(192,168,25,148);                                		// IP address of this SimStack
SERVER_IP(192,168,25,60);                                   		// IP of PSX Server
SERVER_PORT(10748);                                         		// Port of PSX Server

SIMSTACK_ADDON_INPUT_BOARDS(0);                         			// Number of INPUT addon boards - 1 to 4.  Do not include Foundation Board!
SIMSTACK_ADDON_OUTPUT_BOARDS(0);                            		// Number of OUTPUT addon boards - 1 to 7.  Do not include Foundation Board!

#define SWITCHES                                       		     // Include Switch code - Either Switches or CBs, not both!
#define LIGHTS                                         	 	     // Include Lights code
#define NOTIFY_VARS
#define ANALOG
#define DRIVES
#define HARD_RESET_D6
 /********************************************************************************************************
 *  CORE SYSTEM INCLUDES - DO NOT EDIT!                                                                  *
 *********************************************************************************************************
 *                                                                                                       *
 *  This must come AFTER the definitions above as they are referenced in the below                       *
 *  These are CRITICAL and must be included in all instances of code.                                    *
 *                                                                                                       */
 #include <SPI.h>                   // Required for many hardware interfaces                             *
 #include <Ethernet.h>              //                                                                   *
 #include <EthernetClient.h>        //                                                                   *
 #include <EEPROM.h>		      //														*
 #include <utility/w5100.h>         // Improve timeout on the ethernet //CHEWS UP 50 BYTES!!!!!          *
 #include <PSXCommon.h>             // Common functions for almost all PSX Code.                         *
 #include <PSXPower.h>              // Master Dim and Test                                               *
 #include <PSXMCP23S17.h>           //                                                                   *
 #include <PSXSwitch.h>             //                                                                   *
 #include <PSXAnalog.h>             //                                                                   *
 #include <PSXArray.h>              //                                                                   *
 #include <PSXInput.h>              //                                                                   *
 #include <PSXOutput.h>             //                                                                   *
 #include <Tlc5940.h>               //                                                                   *
 #include <PSXDrive.h>              //                                                                   *
 /*******************************************************************************************************/

QS_VAR_ARRAY {&MdtVoltages,&LtVoltages,&OutFloCabAlt};
QI_VAR_ARRAY {&ManLdgAltOn};
QH_VAR_ARRAY {&OutflowManL,&OutflowManR,&Elt};

uint16_t novar=7889;

//==========================================================================================================
// INPUTS AND OUTPUTS
//==========================================================================================================

//  INPUTS - Digital - Switches, Encoders etc
// ---------------------------------------------------------------------------------------------------------

PSXSwitch Inputs[]= {                         			// Array to hold all inputs - index in array is input pin
	PSXSwitch(ROTARYNULL,&CabAltContSel,ON,2),			// Foundation Pin 1 - Cabin Alt Control AUTO SELECT B
	PSXSwitch(ROTARYNULL,&CabAltContSel,BOTH,1,0),		// Foundation Pin 2 - Cabin Alt Control AUTO SELECT A
	PSXSwitch(SIMPLE,&LdgAltPush,BOTH,1,1),				// Foundation Pin 3 - LDG ALT PUSH ON
	PSXSwitch(BIG,&OutflowManR,BOTH,0,1),				// Foundation Pin 4 - MAN R Outflow
	PSXSwitch(SIMPLE,&Elt,BOTH,1,5),					// Foundation Pin 5 - ELT ON
	PSXSwitch(SIMPLE,&Elt,BOTH,2,5),					// Foundation Pin 6 - ELT TEST/RESET
	PSXSwitch(BLANKIN),								// Foundation Pin 7 - NOT CONNECTED
	PSXSwitch(BLANKIN),								// Foundation Pin 8 - NOT CONNECTED
	PSXSwitch(SIMPLE,&OutflowTogg,BOTH,1,0),			// Foundation Pin 9 - OUTFLOW VALVES CLOSE
	PSXSwitch(SIMPLE,&OutflowTogg,BOTH,-1,0),			// Foundation Pin 10 - OUTFLOW VALVES OPEN
	PSXSwitch(BIG,&OutflowManL,BOTH,0,1),				// Foundation Pin 11 - MAN L Outflow
	PSXSwitch(GENERAL_IN,&novar),		          		// Foundation Pin 12 Motion action - LOAD light sense
	PSXSwitch(GENERAL_IN,&novar),						// Foundation Pin 13 Motion action - ACTIVE light sense
	PSXSwitch(GENERAL_IN,&novar)						// Foundation Pin 14 Motion action - POWER light sense

};

//  INPUTS - ANALOG - Onboard
// ---------------------------------------------------------------------------------------------------------

	PSXAnalog onboardAnalog0(OTHER_ANALOG,1,&LdgAltTurn); 	// Analog pin 0, Landing Alt

//  OUTPUTS - Lights etc
// ---------------------------------------------------------------------------------------------------------

SET_OUTPUT_DEFAULTS();

PSXOutput Outputs[] = {								// Create array of outputs - index=pin
	PSXOutput(BLANKOUT,gT40),						// Foundation Output 1 - NOT IN USE
	PSXOutput(BACKLIGHT,gT44),						// Foundation Output 2 - Backlighting for Cabin Pressurisation Panel
	PSXOutput(BACKLIGHT,gR8098ab),					// Foundation Output 3 - Backlighting for ELT Panel
	PSXOutput(BLANKOUT,gT44),						// Foundation Output 4 - Blank
	PSXOutput(BLANKOUT,gT40),						// Foundation Output 5 - Outflow Valve Left (0 - 2900 PWM @ 12v)
	PSXOutput(BLANKOUT,gT40),						// Foundation Output 6 - Outflow Valve Right (0 - 2900 PWM @ 12v)
	PSXOutput(ELTLIGHT,&Elt,nonDimC614),				// Foundation Output 7 - ELT ON LED
	PSXOutput(GENERAL_OUT,gT40)						// Foundation Output 8 - Motion Relay out
};

// Create the Drive instance(s) with the following conditions:
// (Type of hardware, Type of Gauge, Pin Number (the Array index))
// OUTPUTS - Gauge Levers etc
// ---------------------------------------------------------------------------------------------------

PSXDrive OutflowL=PSXDrive(PWM,OUTFLOW,4,0,2800);
PSXDrive OutflowR=PSXDrive(PWM,OUTFLOW,5,0,2800);

long lastval=0;		//Ensures we only send the value if it has changed

bool manAltFlag=false;	// flag to indicate manual alt selection is enabled

// Motion Control additional vars
//--------------------------------
bool motionButtonPressed=false;			// track if button is pressed with timer
SSTimer motionTimer=SSTimer(500);		// 5 second timer for motion after button press to stop repetition

//==========================================================================================================
//  SETUP - Runs once - intialises all items
//==========================================================================================================
void setup() {
	SETUP_INIT();                                                       	// Essential - stop watchdog, begin SPI
     SETUP_NOTIFY();
	SETUP_SWITCH_INPUTS();                                                // Setup Digital Switches and Arrays
	SETUP_ANALOG_INPUTS();
	analog_AntiJitter=5;
	SETUP_DIGITAL_OUTPUTS();                                              // Setup Digital Outputs and Arrays
	SETUP_NETWORKING();                                                   // Start PSX Ethernet client
	SETUP_WATCHDOG();                                                     // Enable watchdog timer to catch 'Hang'
	//MANUAL_SET_OUTPUT(0,4095);
}

//==========================================================================================================
//  MAIN LOOP - Loops continuously
//==========================================================================================================
void loop(){
	if (dataAvailable){                                                   // Flag - We have  Ethernet data - lets process!

	CHECK_SYSTEM_COMMANDS {                                          	// Check for system commands and process (e.g. load1,2,3, id etc)
		UPDATE_SYSTEM();                                                 // Action any commands
		CHECK_SIT_LOAD();                                                // If situation load just completed, initialise switch states
		ONLOAD_SET_DRIVE(OutflowL);								// Set Brake Pressure Accumulator Indicator
		ONLOAD_SET_DRIVE(OutflowR);								// Set Brake Pressure Accumulator Indicator
	}

	CHECK_QS {    		                                             	// if a Qs received, process
		CHECK_LIGHT_VOLTAGES {UPDATE_LIGHTS();}
		CHECK_DIMTEST_VOLTAGES {UPDATE_DIMTEST();}
		CHECK_OUTFLOWS {UPDATE_OUTFLOWS(OutflowL, OutflowR);}            // Update the target values
	}

	CHECK_QI {                                                       	// if a Qi received, process
		if(qIndex==ManLdgAltOn){
			if(atoi(qChars)==1){
				manAltFlag=true;
			} else {
				manAltFlag=false;
			}
		}
	}

	CHECK_QH {                                                           	// if a Qh received, process
		CHECK_DIMTEST_SWITCH {UPDATE_DIMTEST_SWITCH();}                	// If Indicator Dim / Test changes, action - must be first in check
		else if (qIndex==OutflowManL){SET_DRIVE_RATE(OutflowL);}         // Set the rate of change for each gauge
		else if (qIndex==OutflowManR){SET_DRIVE_RATE(OutflowR);}       	// Set the rate of change for each gauge
		else if (qIndex==Elt){UPDATE_OUTPUT(6);}
		/*else if (qIndex==Elt){
			if(((atoi(qChars) >> 3) & 1)==1 || ((atoi(qChars) >> 13) & 1)==1){ // If ELT Light is on (Bit 8) or MD&T Active (Bit 8192)
				MANUAL_SET_OUTPUT(6,4095);						// Turn ON ELT LED
			} else {
				MANUAL_SET_OUTPUT(6,0);							// Turn OFF ELT LED
			}
		}*/

		//motion test
		else if(qIndex==11211){
			sendMotionPush();
		}
	}

	CHECK_ADDON_COMMANDS();                                          	// Process any "addon=" commands - do after Q codes for speed.
	CLEANUP_NETWORK_DATA();                                          	// Resets Ethernet, cleaning up any recieved data
	}

	if(ANALOG_CHANGED(onboardAnalog0)!=9999){
		float minval=5;										// Pot Min Val
		float maxval=1020;										// Pot Max Val
		float conval=61.90;										// (PSX Range / (MinVal - MaxVal))
		float inval=onboardAnalog0.getQvalue(); 					// Get Pot Value
		inval=(inval>maxval?maxval:inval); 						// Slightly less than Max - so we get Max.
		inval=(inval<minval?minval:inval);							// Slightly more than Min - so we get Min.
		inval=(inval-minval)*conval;								// Conversion from Physical to PSX.
		long outval=long(inval);
		if((inval!=lastval) && manAltFlag==true){
			lastval=inval;
			client.print("Qh297=");								// Aisle Stand Panel Backlight
			client.println(outval);
		}
	}

	// The Outflow gauges are moved on a timer - check the timer and adjust the gauge if required
	CHECK_DRIVE_TIMER {
		UPDATE_DRIVE(OutflowL);   								// Following updates from PSX update the hardware using UPDATE_DRIVE()
		UPDATE_DRIVE(OutflowR);   								// Following updates from PSX update the hardware using UPDATE_DRIVE()
	}

	CHECK_DIGITAL_INPUTS();                                             	// Checks for interrupts on switches and encoders and action

	if(blockingFlag==false){
		if(generalInputFlag){
			char _buffer[20];
			int qvar=7889;
			int myState=MANUAL_GET_INPUT();
			if (INTERRUPT_PIN()==11){qvar=7889;}
			else if(INTERRUPT_PIN()==12){qvar=7890;}
			else if(INTERRUPT_PIN()==13){qvar=7891;}
			//sprintf_P(_buffer,PSTR("Qe%d=%d"),qvar,myState);
     		//client.println((String)_buffer);
     		client.print("Motion: Light Pin:");
     		client.print(INTERRUPT_PIN());
     		client.print("  state:");
     		client.print(myState);
			generalInputFlag=false;
		}
  	}

	UPDATE_DIGITAL_OUTPUTS();                                             // if outputs (Lights etc) require updating, sends update

	CHECK_OUTFLOW_RATE_LOCAL(OutflowL,OutflowR);

	CHECK_FOR_NETWORK_DATA();      			                    	// GET NEXT ETHERNET STREAM
	RESET_WATCHDOG();                                                     // Pat the WatchDog
}

void checkMotionTimer(){
	if(motionTimer.expired()){
		motionButtonPressed=false;
	  	//turn off button press relay
	  	MANUAL_SET_OUTPUT(7,0);
	  	client.println("Motion Timer: elapsed. Pressed=false");
	}
}

void sendMotionPush(){
	//checktimer and pushstate
	if(motionButtonPressed){
		//button press already active, do nothing
		client.println("Motion Press: NO ! Motion timer still active!");
	} else {
	  //turn on motion button
	  MANUAL_SET_OUTPUT(7,4095);
	  client.println("Motion Press: Now");
	  motionButtonPressed=true;
	  motionTimer.reset();
	}
}
```

---

## PSXKeypad
*From: PSXKeypad.h*

CDU keypad matrix scanner (9×8) for the SimStack MCP panel.

### Methods

- `void initKeypad(PSXMCP23S17 *myChip)` — Initialise the MCP23S17 I/O expander for matrix scanning.
  - `myChip`: Pointer to the PSXMCP23S17 instance controlling this CDU's expander.
- `void updateCduKeypress(PSXMCP23S17 *myChip)` — Scan the key matrix and send any keypress to PSX.
  - `myChip`: Pointer to the PSXMCP23S17 instance controlling this CDU's expander.

### Example sketch: cdupsx.ino

```cpp
#include <SPI.h>
#include <PSXMCP23S17.h>
#include <EthernetClient.h>
#include <PSXKeypad.h>

EthernetClient client;          ///< Ethernet client — populated by Ethernet library in a full sketch.

PSXMCP23S17 cduChip(0);        ///< MCP23S17 at hardware address 0 (A2:A0 = 000).
PSXKeypad leftCdu(401);         ///< Left CDU keypad (Qh401 = KeybCduL).

/** ISR for MCP23S17 INT0 (D2) — scans the key matrix. */
void onMcpInterrupt() {
    leftCdu.updateCduKeypress(&cduChip);
}

void setup() {
    SPI.begin();
    leftCdu.initKeypad(&cduChip);
    attachInterrupt(0, onMcpInterrupt, FALLING);    // INT0 = D2
}

void loop() {
}
```

---

## PSXLedControl
*From: PSXLedControl.h*

Drives daisy-chained MAX7219/MAX7221 7-segment display controllers.

### Methods

- `void updateLedMdt(uint8_t val)` — Update the cached MDT voltage for this display's brightness circuit.
  - `val`: New circuit voltage (0–1000 range from PSXPower::getvoltage()).
- `void updateLedPower()` — Recompute and apply display brightness from the cached MDT voltage.
  - Note: Reads the MDT circuit via PSXPower and writes the MAX7219 intensity register.
- `void updateVsFlag()` — Update the VS mode selection flag from the current MCP state.
  - Note: Sets `VsMcpSelFlag` and `McpLcdFlag` for use by the main sketch loop.
- `void initLedSegments()` — Initialize all MAX7219 devices using the default CS pin (MAX_CS_PIN).
  - Note: Configures decode mode, scan limit, intensity, and brings devices out of shutdown.
- `void initLedSegments(uint8_t selline)` — Initialize all MAX7219 devices using a specified CS pin.
  - `selline`: GPIO pin number to use as SPI chip-select for this MAX7219 chain.
- `void clearDisplay(int addr)` — Blank all digits on one MAX7219 device.
  - `addr`: Device index (0 = first chip in chain).
- `void setScanLimit(int addr, int limit)` — Set the scan limit (number of active digits) on one MAX7219 device.
  - `addr`: Device index.
  - `limit`: Digit scan limit (0 = 1 digit active, 7 = all 8 digits active).
- `void shutdown(int addr, bool status)` — Put one MAX7219 device into or out of shutdown mode.
  - `addr`: Device index.
  - `status`: `true` to enter shutdown (display off), `false` for normal operation.
- `void setChar(int addr, int digit, char value, boolean dp)` — Write one 7-segment character to a specific digit position.
  - `addr`: Device index.
  - `digit`: Digit position (0 = leftmost digit on this device).
  - `value`: ASCII character to display (looked up in `charTable).`
  - `dp`: `true` to illuminate the decimal point segment for this digit.
- `uint8_t digitCount()` — Number of digit positions addressable on this chain.
  - Returns: Chip count × 8 — valid positions are 0 … digitCount()-1.
- `void putChar(uint8_t pos, char value, bool dp = false)` — Write one character at an absolute chain position.
  - `pos`: Digit position (0 = left-most digit of chip 0, running left to right across the whole chain). Positions past digitCount()-1 are ignored.
  - `value`: ASCII character to display (looked up in `charTable;` unsupported characters render blank).
  - `dp`: `true` to illuminate this digit's decimal point.
- `uint8_t putText(uint8_t pos, const char* text)` — Write a string starting at an absolute chain position, left to right. A `'.'` or `','` immediately following a character is folded into that character's decimal-point segment and does **not** consume a digit position, so
  - `pos`: Starting digit position (0 = left-most digit of chip 0).
  - `text`: NUL-terminated string to display. `NULL` is treated as empty.
  - Returns: Number of digit positions actually consumed — compare against the expected width to detect truncation at the end of the chain.
- `void clearRange(uint8_t pos, uint8_t len)` — Blank a run of digits starting at an absolute chain position.
  - `pos`: Starting digit position (0 = left-most digit of chip 0).
  - `len`: Number of positions to blank; clipped at the end of the chain.

### Public Variables

- `byte McpLcdFlag`
- `bool VsMcpSelFlag`

### Example sketch: SevenSegFreeText.ino

```cpp
#include <Arduino.h>
#include <config.h>

// SimStack / Panel Info
// --------------------------
SIMSTACK_CODE(7SF);                                                     // 3 characters, unique on the network
SIMSTACK_DESCRIPTION(7SEG FREE TEXT DEMO);

SIMSTACK_IP(192,168,25,150);
SERVER_IP(192,168,25,60);
SERVER_PORT(10748);

SIMSTACK_ADDON_INPUT_BOARDS(0);
SIMSTACK_ADDON_OUTPUT_BOARDS(0);
SIMSTACK_ADDON_7SEG_CHIPS(2);                                           // 2 MAX7219 chips = 16 digit positions

#define LIGHTS
#define LED_SEGMENTS

/********************************************************************************************************
 *  CORE SYSTEM INCLUDES - DO NOT EDIT!                                                                 *
 ********************************************************************************************************/
 #include <SPI.h>
 #include <Ethernet.h>
 #include <EthernetClient.h>
 #include <EEPROM.h>
 #include <utility/w5100.h>
 #include <PSXCommon.h>
 #include <PSXPower.h>
 #include <PSXMCP23S17.h>
 #include <PSXOutput.h>
 #include <Tlc5940.h>
 #include <PSXLedControl.h>
 #include <PSXLedWindow.h>
/*******************************************************************************************************/

/* PSX Q-codes this panel subscribes to. Every lexicon variable a sketch uses is declared by
   the sketch itself — the value is the PSX Q number. */
uint16_t MdtVoltages=323;                                               // Qs - master dim & test (always required)
uint16_t LtVoltages=324;                                                // Qs - lighting dimmer  (always required)
uint16_t LtIndTest=183;                                                 // Qh - indicator test   (always required)
uint16_t McpWdoSpd=32;                                                  // Qi - MCP speed window
uint16_t McpWdoAlt=35;                                                  // Qi - MCP altitude window
uint16_t McpLcd=36;                                                     // Qi - MCP display state: 0 off, 1 normal, 2 test

QS_VAR_ARRAY {&MdtVoltages,&LtVoltages};
QI_VAR_ARRAY {&McpWdoAlt,&McpWdoSpd,&McpLcd};
QH_VAR_ARRAY {&LtIndTest};

//==========================================================================================================
// OUTPUTS
//==========================================================================================================

SET_OUTPUT_DEFAULTS();

PSXOutput Outputs[] = {
    PSXOutput(BACKLIGHT,gT137),                                         // Foundation Board - Output 1
    PSXOutput(BACKLIGHT,gT137)                                          // Foundation Board - Output 2
};

//  OUTPUTS - LED 7 Segment Displays
// ---------------------------------------------------------------------------------------------------------

PSXLedControl myLedControl(gT137, NUM_MAX);                             // power circuit + chip count

/* Free-form field layout on the 16-position chain. No PSXLedWindow objects at all. */
const byte ALT_POS=0;                                                   // altitude field: positions 0-7
const byte ALT_LEN=8;
const byte SPD_POS=8;                                                   // speed field: positions 8-15
const byte SPD_LEN=8;

//==========================================================================================================
//  DISPLAY HELPERS
//==========================================================================================================

/**
 * @brief Show the MCP altitude (hundreds of feet) right-aligned in the altitude field.
 * @param feetHundreds the PSX McpWdoAlt value, 0 … 500
 */
void showAltitude(int feetHundreds) {
    char buf[ALT_LEN+1];

    sprintf(buf,"%6d00",feetHundreds);                                  // PSX sends hundreds - add the two zeroes
    myLedControl.putText(ALT_POS, buf);                                 // 8 chars = right-aligned in the field
}

/**
 * @brief Show the MCP speed in the speed field: IAS as knots, 400+ as a Mach number.
 * @param speed the PSX McpWdoSpd value, 0 … 1950
 *
 * Values of 400 and above are Mach x 1000, so 842 displays as "0.842" — the '.' folds into
 * the leading zero's decimal point and costs no digit position.
 */
void showSpeed(int speed) {
    char buf[SPD_LEN+1];

    myLedControl.clearRange(SPD_POS, SPD_LEN);                          // blank the whole field first
    if(speed>950){                                                      // AFDS blanks the window above 950 kt
        return;
    }
    if(speed>=400){
        sprintf(buf,"0.%03d",speed);                                    // Mach - 4 digit positions
    } else {
        sprintf(buf,"%4d",speed);                                       // IAS knots
    }
    myLedControl.putText(SPD_POS, buf);
}

/**
 * @brief Lamp-test pattern: every digit on the chain lit, decimal points included.
 */
void showLampTest() {
    for(uint8_t pos=0; pos<myLedControl.digitCount(); pos++){
        myLedControl.putChar(pos, '8', true);                           // putChar addresses one position
    }
}

//==========================================================================================================
//  SETUP - Runs once
//==========================================================================================================
void setup() {
    SETUP_INIT();                                                       // Essential - stop watchdog, begin SPI
    SETUP_DIGITAL_OUTPUTS();                                            // Setup Digital Outputs and Arrays
    SETUP_7SEGMENT_DISPLAY(15);                                         // CS pin (15 = A1) - initialises myLedControl
    SETUP_NETWORKING();                                                 // Start PSX Ethernet client
    SETUP_WATCHDOG();                                                   // Enable watchdog timer to catch 'Hang'
}

//==========================================================================================================
//  MAIN LOOP
//==========================================================================================================
void loop(){
  if (dataAvailable){                                                   // Flag - we have Ethernet data

    CHECK_SYSTEM_COMMANDS {
      UPDATE_SYSTEM();
      CHECK_SIT_LOAD_BASIC();                                           // no switch inputs on this panel
    }

    CHECK_QS {
      CHECK_LIGHT_VOLTAGES {
        UPDATE_LIGHTS();
        myLedControl.updateLedPower();                                  // track the panel dimmer
      }
      CHECK_DIMTEST_VOLTAGES {UPDATE_DIMTEST();}
    }

    CHECK_QI {
      if(qIndex==McpWdoAlt){
        showAltitude(atoi(qChars));
      } else if(qIndex==McpWdoSpd){
        showSpeed(atoi(qChars));
      } else if(qIndex==McpLcd){                                        // 0 = off, 1 = normal, 2 = lamp test
        int state=atoi(qChars);
        myLedControl.updateLedMdt(state);                               // wakes the chain (nothing shows until this)
        if(state==2){
          showLampTest();
        } else if(state==1){
          myLedControl.clearRange(0, myLedControl.digitCount());
        }
      }
    }

    CLEANUP_NETWORK_DATA();                                             // Resets Ethernet, cleaning up any received data
  }

  UPDATE_DIGITAL_OUTPUTS();                                             // if outputs (Lights etc) require updating, send update
  CHECK_FOR_NETWORK_DATA();                                             // GET NEXT ETHERNET STREAM
  RESET_WATCHDOG();                                                     // Pat the WatchDog
}
```

---

## PSXLedWindow
*From: PSXLedWindow.h*

Represents one logical 7-segment display window on a MAX7219-driven MCP panel.

### Methods

- `int getValue()` — Return the last value written to this window.
  - Returns: Cached integer value (before conversion to 7-segment format).
- `void updateLedWindow(int newvalue)` — Write a new value to the 7-segment display window.
  - `newvalue`: Integer to display, formatted according to `_type.` Special values: REFRESH=9999 (redisplay current), MCP_TEST=8888, MCP_BLANK=7777.

### Example sketch: SevenSegFreeText.ino

```cpp
#include <Arduino.h>
#include <config.h>

// SimStack / Panel Info
// --------------------------
SIMSTACK_CODE(7SF);                                                     // 3 characters, unique on the network
SIMSTACK_DESCRIPTION(7SEG FREE TEXT DEMO);

SIMSTACK_IP(192,168,25,150);
SERVER_IP(192,168,25,60);
SERVER_PORT(10748);

SIMSTACK_ADDON_INPUT_BOARDS(0);
SIMSTACK_ADDON_OUTPUT_BOARDS(0);
SIMSTACK_ADDON_7SEG_CHIPS(2);                                           // 2 MAX7219 chips = 16 digit positions

#define LIGHTS
#define LED_SEGMENTS

/********************************************************************************************************
 *  CORE SYSTEM INCLUDES - DO NOT EDIT!                                                                 *
 ********************************************************************************************************/
 #include <SPI.h>
 #include <Ethernet.h>
 #include <EthernetClient.h>
 #include <EEPROM.h>
 #include <utility/w5100.h>
 #include <PSXCommon.h>
 #include <PSXPower.h>
 #include <PSXMCP23S17.h>
 #include <PSXOutput.h>
 #include <Tlc5940.h>
 #include <PSXLedControl.h>
 #include <PSXLedWindow.h>
/*******************************************************************************************************/

/* PSX Q-codes this panel subscribes to. Every lexicon variable a sketch uses is declared by
   the sketch itself — the value is the PSX Q number. */
uint16_t MdtVoltages=323;                                               // Qs - master dim & test (always required)
uint16_t LtVoltages=324;                                                // Qs - lighting dimmer  (always required)
uint16_t LtIndTest=183;                                                 // Qh - indicator test   (always required)
uint16_t McpWdoSpd=32;                                                  // Qi - MCP speed window
uint16_t McpWdoAlt=35;                                                  // Qi - MCP altitude window
uint16_t McpLcd=36;                                                     // Qi - MCP display state: 0 off, 1 normal, 2 test

QS_VAR_ARRAY {&MdtVoltages,&LtVoltages};
QI_VAR_ARRAY {&McpWdoAlt,&McpWdoSpd,&McpLcd};
QH_VAR_ARRAY {&LtIndTest};

//==========================================================================================================
// OUTPUTS
//==========================================================================================================

SET_OUTPUT_DEFAULTS();

PSXOutput Outputs[] = {
    PSXOutput(BACKLIGHT,gT137),                                         // Foundation Board - Output 1
    PSXOutput(BACKLIGHT,gT137)                                          // Foundation Board - Output 2
};

//  OUTPUTS - LED 7 Segment Displays
// ---------------------------------------------------------------------------------------------------------

PSXLedControl myLedControl(gT137, NUM_MAX);                             // power circuit + chip count

/* Free-form field layout on the 16-position chain. No PSXLedWindow objects at all. */
const byte ALT_POS=0;                                                   // altitude field: positions 0-7
const byte ALT_LEN=8;
const byte SPD_POS=8;                                                   // speed field: positions 8-15
const byte SPD_LEN=8;

//==========================================================================================================
//  DISPLAY HELPERS
//==========================================================================================================

/**
 * @brief Show the MCP altitude (hundreds of feet) right-aligned in the altitude field.
 * @param feetHundreds the PSX McpWdoAlt value, 0 … 500
 */
void showAltitude(int feetHundreds) {
    char buf[ALT_LEN+1];

    sprintf(buf,"%6d00",feetHundreds);                                  // PSX sends hundreds - add the two zeroes
    myLedControl.putText(ALT_POS, buf);                                 // 8 chars = right-aligned in the field
}

/**
 * @brief Show the MCP speed in the speed field: IAS as knots, 400+ as a Mach number.
 * @param speed the PSX McpWdoSpd value, 0 … 1950
 *
 * Values of 400 and above are Mach x 1000, so 842 displays as "0.842" — the '.' folds into
 * the leading zero's decimal point and costs no digit position.
 */
void showSpeed(int speed) {
    char buf[SPD_LEN+1];

    myLedControl.clearRange(SPD_POS, SPD_LEN);                          // blank the whole field first
    if(speed>950){                                                      // AFDS blanks the window above 950 kt
        return;
    }
    if(speed>=400){
        sprintf(buf,"0.%03d",speed);                                    // Mach - 4 digit positions
    } else {
        sprintf(buf,"%4d",speed);                                       // IAS knots
    }
    myLedControl.putText(SPD_POS, buf);
}

/**
 * @brief Lamp-test pattern: every digit on the chain lit, decimal points included.
 */
void showLampTest() {
    for(uint8_t pos=0; pos<myLedControl.digitCount(); pos++){
        myLedControl.putChar(pos, '8', true);                           // putChar addresses one position
    }
}

//==========================================================================================================
//  SETUP - Runs once
//==========================================================================================================
void setup() {
    SETUP_INIT();                                                       // Essential - stop watchdog, begin SPI
    SETUP_DIGITAL_OUTPUTS();                                            // Setup Digital Outputs and Arrays
    SETUP_7SEGMENT_DISPLAY(15);                                         // CS pin (15 = A1) - initialises myLedControl
    SETUP_NETWORKING();                                                 // Start PSX Ethernet client
    SETUP_WATCHDOG();                                                   // Enable watchdog timer to catch 'Hang'
}

//==========================================================================================================
//  MAIN LOOP
//==========================================================================================================
void loop(){
  if (dataAvailable){                                                   // Flag - we have Ethernet data

    CHECK_SYSTEM_COMMANDS {
      UPDATE_SYSTEM();
      CHECK_SIT_LOAD_BASIC();                                           // no switch inputs on this panel
    }

    CHECK_QS {
      CHECK_LIGHT_VOLTAGES {
        UPDATE_LIGHTS();
        myLedControl.updateLedPower();                                  // track the panel dimmer
      }
      CHECK_DIMTEST_VOLTAGES {UPDATE_DIMTEST();}
    }

    CHECK_QI {
      if(qIndex==McpWdoAlt){
        showAltitude(atoi(qChars));
      } else if(qIndex==McpWdoSpd){
        showSpeed(atoi(qChars));
      } else if(qIndex==McpLcd){                                        // 0 = off, 1 = normal, 2 = lamp test
        int state=atoi(qChars);
        myLedControl.updateLedMdt(state);                               // wakes the chain (nothing shows until this)
        if(state==2){
          showLampTest();
        } else if(state==1){
          myLedControl.clearRange(0, myLedControl.digitCount());
        }
      }
    }

    CLEANUP_NETWORK_DATA();                                             // Resets Ethernet, cleaning up any received data
  }

  UPDATE_DIGITAL_OUTPUTS();                                             // if outputs (Lights etc) require updating, send update
  CHECK_FOR_NETWORK_DATA();                                             // GET NEXT ETHERNET STREAM
  RESET_WATCHDOG();                                                     // Pat the WatchDog
}
```

---

## PSXLexicon
*From: PSXLexicon.h*

Maps common names to PSX Q-code network variable pointers.

### Public Variables

- `int* qCode` — Pointer to the Q-code variable array.

---

## PSXMCP23S17
*From: PSXMCP23S17.h*

MCP23S17 SPI I/O expander driver for SimStack input boards.

### Methods

- `uint16_t port()` — Read the current state of all 16 GPIO pins.
  - Returns: 16-bit value: bits 0–7 = Port A (GPA0–GPA7), bits 8–15 = Port B (GPB0–GPB7).
  - Note: Performs two 8-bit SPI reads (GPIOA then GPIOB) in one CS assertion.
- `int readPin(uint8_t pin)` — Read the state of a single GPIO pin.
  - `pin`: Pin number 0–15 (0–7 = GPA0–GPA7, 8–15 = GPB0–GPB7).
  - Returns: 0 or 1; -1 if `pin` is out of range.
- `uint16_t intFlag()` — Read the interrupt flag register (which pins triggered the interrupt).
  - Returns: 16-bit bitmask: bit set = that pin caused the interrupt.
- `uint16_t intCapture()` — Read the interrupt capture register (pin states at time of interrupt).
  - Returns: 16-bit snapshot of GPIO port values captured when the interrupt fired.
- `uint16_t readAddress(byte addr)` — Read a 16-bit register pair (port A and B) from the chip.
  - `addr`: Register address for port A (port B = addr + 1 in Bank=0 layout).
  - Returns: Combined 16-bit value (low byte = port A, high byte = port B).
- `uint8_t readByte(byte addr)` — Read a single 8-bit register from the chip.
  - `addr`: MCP23S17 register address (Bank=0 layout).
  - Returns: Register value.
- `void writeByte(byte addr, byte data)` — Write a single 8-bit register on the chip.
  - `addr`: MCP23S17 register address (Bank=0 layout).
  - `data`: Value to write.

### Public Variables

- `const static uint16_t SPI_TIMEOUT` — Max SPI busy-wait iterations before aborting — prevents hang if SPI glitches.
- `const static uint16_t ALLON` — All 16 pins high (input: all pulled up).
- `const static uint16_t ALLOFF` — All 16 pins low.
- `const static uint8_t IOCONA` — IOCON register for port A (Bank=0, address 0x0A).
- `const static uint8_t IOCONB` — IOCON register for port B (Bank=0, address 0x0B).
- `const static uint8_t IOCON` — Alias for IOCONA.
- `const static uint8_t MIRROR` — IOCON MIRROR bit (bit 6): mirror INTA/INTB so either port's interrupt drives both pins.
- `const static uint8_t INTPOL` — IOCON INTPOL bit (bit 1): INT pin active-high.
- `const static uint8_t INTPOL0` — IOCON INTPOL = 0: INT pin active-low (default).
- `const static uint8_t IODIRA` — I/O direction register port A (1=input, 0=output).
- `const static uint8_t IODIRB` — I/O direction register port B.
- `const static uint8_t IODIR` — Alias for IODIRA.
- `const static uint8_t IOPOLA` — Input polarity register port A (1=invert).
- `const static uint8_t IOPOLB` — Input polarity register port B.
- `const static uint8_t IOPOL` — Alias for IOPOLA.
- `const static uint8_t GPINTENA` — Interrupt-on-change enable register port A.
- `const static uint8_t GPINTENB` — Interrupt-on-change enable register port B.
- `const static uint8_t GPINTEN` — Alias for GPINTENA.
- `const static uint8_t DEFVALA` — Default value register port A (compare reference for interrupt).
- `const static uint8_t DEFVALB` — Default value register port B.
- `const static uint8_t DEFVAL` — Alias for DEFVALA.
- `const static uint8_t INTCONA` — Interrupt control register port A (0=change from previous, 1=compare to DEFVAL).
- `const static uint8_t INTCONB` — Interrupt control register port B.
- `const static uint8_t INTCON` — Alias for INTCONA.
- `const static uint8_t GPPUA` — Pull-up resistor configuration register port A (1=100k pull-up enabled).
- `const static uint8_t GPPUB` — Pull-up resistor configuration register port B.
- `const static uint8_t GPPU` — Alias for GPPUA.
- `const static uint8_t INTFA` — Interrupt flag register port A (read-only; bit=1 if pin caused interrupt).
- `const static uint8_t INTFB` — Interrupt flag register port B.
- `const static uint8_t INTF` — Alias for INTFA.
- `const static uint8_t INTCAPA` — Interrupt capture register port A (read-only; GPIO state at time of interrupt).
- `const static uint8_t INTCAPB` — Interrupt capture register port B.
- `const static uint8_t INTCAP` — Alias for INTCAPA.
- `const static uint8_t GPIOA` — GPIO port A data register (0x12 in Bank=0 layout).
- `const static uint8_t GPIOB` — GPIO port B data register (0x13 in Bank=0 layout).
- `const static uint8_t GPIO` — Alias for GPIOA.

### Example sketch: CAL_Call_Panel.ino

```cpp
#include <Arduino.h>
#include <config.h>
//==========================================================================================================

// SimStack / Panel Info
// --------------------------
SIMSTACK_CODE(CAL); // 3 Numbers / Characters ONLY!                   	// Unique on Network.  ** Used for MAC address ** can be letters / numbers
SIMSTACK_DESCRIPTION(Call Panel);	                    	               // Panel Description displayed in Router - AS SHORT AS POSSIBLE

SIMSTACK_IP(192,168,1,239);                                             	// IP address of this SimStack
SERVER_IP(192,168,1,10);                                               	// IP of PSX Server
SERVER_PORT(10748);                                                     	// Port of PSX Server

SIMSTACK_ADDON_INPUT_BOARDS(0);                                         	// Number of INPUT addon boards - 1 to 4.  Do not include Foundation Board!
SIMSTACK_ADDON_OUTPUT_BOARDS(0);                                        	// Number of OUTPUT addon boards - 1 to 7.  Do not include Foundation Board!

#define SWITCHES                                       	               // Include Switch code - Either Switches or CBs, not both!
#define LIGHTS                                         	               // Include Lights code
#define NOTIFY_VARS

 /********************************************************************************************************
 *  CORE SYSTEM INCLUDES - DO NOT EDIT!                                                                  *
 *********************************************************************************************************
 *                                                                                                       *
 *  This must come AFTER the definitions above as they are referenced in the below                       *                                                                             *
 *  These are CRITICAL and must be included in all instances of code.                                    *
 *                                                                                                       */
 #include <SPI.h>                   // Required for many hardware interfaces                             *
 #include <EEPROM.h>
 #include <Ethernet.h>              //                                                                   *
 #include <EthernetClient.h>        //                                                                   *
 #include <utility/w5100.h>         // Improve timeout on the ethernet //CHEWS UP 50 BYTES!!!!!          *
 #include <PSXCommon.h>             // Common functions for almost all PSX Code.                         *
 #include <PSXPower.h>              // Master Dim and Test                                               *
 #include <PSXMCP23S17.h>           //                                                                   *
 #include <PSXSwitch.h>             //                                                                   *
 #include <PSXArray.h>              //                                                                   *
 #include <PSXInput.h>              //                                                                   *
 #include <PSXOutput.h>             //                                                                   *
 #include <Tlc5940.h>               //                                                                   *
/*******************************************************************************************************/

QS_VAR_ARRAY {&MdtVoltages,&LtVoltages,&CallPanelDisp};
QI_VAR_ARRAY {};
QH_VAR_ARRAY {};

//==========================================================================================================
// INPUTS AND OUTPUTS
//==========================================================================================================

//  INPUTS - Digital - Switches, Encoders etc
// ---------------------------------------------------------------------------------------------------------

PSXSwitch Inputs[]= {                         		// Array to hold all inputs - index in array is input pin
   PSXSwitch(SIMPLE,&NaiTogg4,BOTH,1,0)			// Input Board Pin 26 - Eng 4 Anti-Ice ON/AUTO
};

//  OUTPUTS - Lights etc
// ---------------------------------------------------------------------------------------------------------

SET_OUTPUT_DEFAULTS();							// Default Output Settings

PSXOutput Outputs[] = {                                // Create array of outputs - index=pin
	PSXOutput(BACKLIGHT,gDivAislePnlT144),  	  	// Backlight
	PSXOutput(BLANKOUT),
	PSXOutput(BLANKOUT),
	PSXOutput(BLANKOUT),
	PSXOutput(GENERAL_OUT),						// Logic Power 28V
	PSXOutput(BLANKOUT),
	PSXOutput(BLANKOUT),
	PSXOutput(BLANKOUT)
};

//==========================================================================================================
//  SETUP - Runs once - intialises all items
//==========================================================================================================
void setup() {

	SETUP_INIT();                                                            // Essential - stop watchdog, begin SPI
	delay(1000);
	Serial.begin(1200);
	delay(1000);
	Serial.print("Simulator Solns\r");
	delay(2000);

	SETUP_NOTIFY();
	//SETUP_SWITCH_INPUTS();                                                 // Setup Digital Switches and Arrays
	SETUP_DIGITAL_OUTPUTS();                                                 // Setup Digital Outputs and Arrays
	SETUP_NETWORKING();                                                      // Start PSX Ethernet client
	MANUAL_SET_OUTPUT(4,4095);
	UPDATE_DIGITAL_OUTPUTS();
	SETUP_WATCHDOG();                                                        // Enable watchdog timer to catch 'Hang'

}

//==========================================================================================================
//  MAIN LOOP - Loops continuously
//==========================================================================================================
void loop(){
	if (dataAvailable){                                                      	// Flag - We have  Ethernet data - lets process!

		CHECK_SYSTEM_COMMANDS {                                             	// Check for system commands and process (e.g. load1,2,3, id etc)
			UPDATE_SYSTEM();                                               	// Action any commands
			CHECK_SIT_LOAD();                                   			// If situation load just completed, initialise switch states (and send)
		}

		CHECK_QS {    		                                           		// if a Qs received, process

			CHECK_LIGHT_VOLTAGES {
				UPDATE_LIGHTS();
				checkLogicPower();
			}
			CHECK_DIMTEST_VOLTAGES {UPDATE_DIMTEST();}
			if(qIndex==CallPanelDisp){
				updateCallPanel();
			}
		}

		CHECK_QI {                                                            // if a Qi received, process
		}

		CHECK_QH {                                                            // if a Qh received, process
		}

		CHECK_ADDON_COMMANDS();                                         		// Process any "addon=" commands - do after Q codes for speed.
		CLEANUP_NETWORK_DATA();                                               // Resets Ethernet, cleaning up any recieved data
	}

	if(!blockingFlag){checkCallPanel();}

	//CHECK_DIGITAL_INPUTS();                                                	// Checks for interrupts on switches and encoders and action
	UPDATE_DIGITAL_OUTPUTS();                                            		// if outputs (Lights etc) require updating, sends update

	CHECK_FOR_NETWORK_DATA();      			                    		// GET NEXT ETHERNET STREAM
	RESET_WATCHDOG();                                                      	// Pat the WatchDog
}

/**
 * Logic power for Call panel
 *
 * Determine if logic circuit of call panel should be powered
 *
 */

 void checkLogicPower(){
	//if logic powered, set on
	MANUAL_SET_OUTPUT(4,4095);
	//else off
	//MANUAL_SET_OUTPUT(3,0);
 }

/**
 * Serial READ Call panel
 *
 * Convert serial incoming to PSX
 * Send Qh413 - RST is 8, NXT is 0, P is 7
 */

 void checkCallPanel(){
	if(Serial.available()){
   		char inByte=Serial.read();
   		if(inByte=='N'){inByte='0';}
   		else if (inByte=='P'){inByte='7';}
   		else if (inByte=='R'){inByte='8';}
 		client.print("Qh413=");
 		client.println(inByte);
 	}
 }

/**
 * Serial SEND Call Panel
 * Send characters to call panel
 *
 * Notes
 * - terminated with \r
 * - remove \n
 * - PSX sends _ as blank so convert to blank line (\r)
 * - 16 char max
 *
 */

 void updateCallPanel(){
	String sendString=qChars;
	sendString.replace("\n","");
	if(qChars[0]=='_'){						// blank string
		sendString=("\r");
	}
	Serial.print(sendString);
 }
```

---

## PSXOutput
*From: PSXOutput.h*

Drives one TLC5940 output channel as a simulator light, indicator, or binary output.

### Methods

- `int getQCode()` — Return the Q-code index for this output.
  - Returns: Value of the Q-code variable pointer (the Q-index).
- `int getQValue()` — Return the cached Q-value last written to this output.
  - Returns: The last decoded Q-value (before brightness scaling).
- `void updateOutput(byte pin, int bit=-1)` — Decode the current PSX Q-value and update the TLC5940 channel.
  - `pin`: TLC5940 channel index (0–15 for first chip; +8 offset for second chip bank).
  - `bit`: Optional bit position within the Q-value for multi-bit types; -1 to use full value.
  - Note: Sets `updateLightFlag` to trigger a TLC5940 update in the main loop. For AVR, the TLC5940 is updated via SPI + bit-banged GSCLK timer.
  - Note: Daisy-chained TLC5940s form one contiguous channel space: the second chip's channels follow the first (the `pin` "+8 offset" above). The chip count is fixed at compile time via `NUM_TLCS` in the TLC library's tlc_config.h, not at runtime.
- `void updateMdtVal(byte val)` — Update the cached MDT voltage value for this output's dim circuit.
  - `val`: New circuit voltage (0–1000 range from PSXPower::getvoltage()).
- `int pwm()` — Return the current computed PWM value for this output.
  - Returns: 12-bit PWM value (0–4095) as last set on the TLC5940 channel.

### Example sketch: FIR_Fire.ino

```cpp
#include <Arduino.h>
#include <config.h>
//=======================================================================================================

// SimStack / Panel Info
// --------------------------
SIMSTACK_CODE(FIR);
SIMSTACK_DESCRIPTION(OVHD Fire Panel);
SIMSTACK_IP(192,168,25,149);
SERVER_IP(192,168,25,60);
SERVER_PORT(10748);
SIMSTACK_ADDON_INPUT_BOARDS(1);
SIMSTACK_ADDON_OUTPUT_BOARDS(1);

// System Switches - Comment out to disable (OFF).
// ----------------------------
#define SWITCHES
#define LIGHTS
#define NOTIFY_VARS
#define HARD_RESET_D6
/********************************************************************************************************
 *  CORE SYSTEM INCLUDES - DO NOT EDIT!                                                                 *
 ********************************************************************************************************
 *
 *  This must come AFTER the definitions above as they are referenced in the below
 *  These are CRITICAL and must be included in all instances of code. */
 #include <SPI.h>                   // Required for many hardware interfaces                             *
 #include <Ethernet.h>              //                                                                   *
 #include <EthernetClient.h>        //                                                                   *
 #include <EEPROM.h>		      //														*
 #include <utility/w5100.h>         // Improve timeout on the ethernet //CHEWS UP 50 BYTES!!!!!          *
 #include <PSXCommon.h>             // Common functions for almost all PSX Code.                         *
 #include <PSXPower.h>              // Master Dim and Test                                               *
 #include <PSXMCP23S17.h>           //                                                                   *
 #include <PSXSwitch.h>             //                                                                   *
 #include <PSXArray.h>              //                                                                   *
 #include <PSXInput.h>              //                                                                   *
 #include <PSXOutput.h>             //                                                                   *
 #include <Tlc5940.h>               //                                                                   *
/*******************************************************************************************************/

QS_VAR_ARRAY {&MdtVoltages,&LtVoltages};
QI_VAR_ARRAY {	&WingBtlLaLt,&WingBtlLbLt,&WingBtlRaLt,&WingBtlRbLt,&ApuBtlLt};
QH_VAR_ARRAY {	&FireEng1,&FireEng2,&FireEng3,&FireEng4,&FireApu,
			&FireArmFwd,&FireArmAft,&FireArmMain,&FireCargoDisch};

//=======================================================================================================
// INPUTS AND OUTPUTS
//=======================================================================================================

//  INPUTS - Digital - Switches, Encoders etc
// ------------------------------------------------------------------------------------------------------

uint16_t cachedHandle[]={0,0,0,0,0};			// store last recieved light state from PSX for each engine
const int ENG1=0;							// shorthand array references.
const int ENG2=1;
const int ENG3=2;
const int ENG4=3;
const int ENGA=4;
const int LIGHTMASK=0x85E;					// Mask to copy current ligth states and clear switch states
										// so we can set switch

// Create the inputs for the various handle positions - note the values must include the
// 'pulled' state - see PSX Network documentation for more details
PSXSwitch Inputs[]= {

	PSXSwitch(ROTARY,&SrceAdcCp,ON,0),			// Foundation Input 1
	PSXSwitch(ROTARY,&SrceAdcCp,ON,0),			// Foundation Board - Input 2
	PSXSwitch(ROTARY,&SrceAdcCp,ON,0),			// Foundation Board - Input 3
	PSXSwitch(ROTARY,&SrceAdcCp,ON,0),			// Foundation Board - Input 4
	PSXSwitch(ROTARY,&SrceAdcCp,ON,0),			// Foundation Board - Input 5
	PSXSwitch(ROTARY,&SrceAdcCp,ON,0),			// Foundation Board - Input 6
	PSXSwitch(ROTARY,&SrceAdcCp,ON,0),			// Foundation Board - Input 7
	PSXSwitch(ROTARY,&SrceAdcCp,ON,0),			// Foundation Board - Input 8
	PSXSwitch(GENERAL_IN,&FireEng1,ON,1025),	// Foundation Board - Input 9 - Eng 1 Pulled & Right
	PSXSwitch(GENERAL_IN,&FireEng1,ON,129),		// Foundation Board - Input 10 - Eng 1 Pulled & Left
	PSXSwitch(FIREHANDLE,&FireEng1,ON,1),		// Foundation Board - Input 11 - Eng 1 Pulled
	PSXSwitch(FIREHANDLE,&FireEng1,ON,0),		// Foundation Board - Input 12 - Eng 1 IN
	PSXSwitch(ROTARY,&SrceAdcCp,ON,0),			// Foundation Board - Input 13
	PSXSwitch(ROTARY,&SrceAdcCp,ON,0),			// Foundation Board - Input 14
	PSXSwitch(ROTARY,&SrceAdcCp,ON,0),			// Foundation Board - Input 15
	PSXSwitch(BIG,&FireArmFwd,BOTH,0,1),		// Foundation Board - Input 16 -
	PSXSwitch(BIG,&FireArmAft,BOTH,0,1),		// Input Board - Input 1
	PSXSwitch(ROTARY,&SrceAdcCp,ON,0),			// Input Board - Input 2
	PSXSwitch(ROTARY,&SrceAdcCp,ON,0),			// Input Board - Input 3
	PSXSwitch(ROTARY,&SrceAdcCp,ON,0),			// Input Board - Input 4
	PSXSwitch(ROTARY,&SrceAdcCp,ON,0),			// Input Board - Input 5
	PSXSwitch(ROTARY,&SrceAdcCp,ON,0),			// Input Board - Input 6
	PSXSwitch(ROTARY,&SrceAdcCp,ON,0),			// Input Board - Input 7
	PSXSwitch(BIG,&FireCargoDisch,BOTH,1,0),	// Input Board - Input 8 - Fire Card DISC Button
	PSXSwitch(ROTARY,&SrceAdcCp,ON,0),			// Input Board - Input 9
	PSXSwitch(ROTARY,&SrceAdcCp,ON,0),			// Input Board - Input 10
	PSXSwitch(ROTARY,&SrceAdcCp,ON,0),			// Input Board - Input 11
	PSXSwitch(ROTARY,&SrceAdcCp,ON,0),			// Input Board - Input 12
	PSXSwitch(GENERAL_IN,&FireEng2,ON,1025),	// Input Board - Input 13 - Eng 2 Pulled & Right (28)
	PSXSwitch(GENERAL_IN,&FireEng2,ON,129),		// Input Board - Input 14 - Eng 2 Pulled & Left  (29)
	PSXSwitch(FIREHANDLE,&FireEng2,ON,1),		// Input Board - Input 15 - Eng 2 Pulled
	PSXSwitch(FIREHANDLE,&FireEng2,ON,0),		// Input Board - Input 16 - Eng 2 IN
	PSXSwitch(GENERAL_IN,&FireEng3,ON,1025),	// Input Board - Input 17 - Eng 3 Pulled & Right
	PSXSwitch(GENERAL_IN,&FireEng3,ON,129),		// Input Board - Input 18 - Eng 3 Pulled & Left
	PSXSwitch(FIREHANDLE,&FireEng3,ON,1),		// Input Board - Input 19 - Eng 3 Pulled
	PSXSwitch(FIREHANDLE,&FireEng3,ON,0),		// Input Board - Input 20 - Eng 3 IN
	PSXSwitch(GENERAL_IN,&FireEng4,ON,1025),	// Input Board - Input 21 - Eng 4 Pulled & Right
	PSXSwitch(GENERAL_IN,&FireEng4,ON,129),		// Input Board - Input 22 - Eng 4 Pulled & Left
	PSXSwitch(FIREHANDLE,&FireEng4,ON,1),		// Input Board - Input 23 - Eng 4 Pulled
	PSXSwitch(FIREHANDLE,&FireEng4,ON,0),		// Input Board - Input 24 - Eng 4 IN
	PSXSwitch(GENERAL_IN,&FireApu,ON,1025),		// Input Board - Input 25 - APU Pulled & Right
	PSXSwitch(GENERAL_IN,&FireApu,ON,129),		// Input Board - Input 26 - APU Pulled & Left
	PSXSwitch(FIREHANDLE,&FireApu,ON,1),		// Input Board - Input 27 - APU Pulled
	PSXSwitch(FIREHANDLE,&FireApu,ON,0)		// Input Board - Input 28 - APU IN
};

//  OUTPUTS - Lights etc
// -----------------------------------------------------------------------------------------------------

SET_OUTPUT_DEFAULTS();

// Create FIRELIGHT and FIRESOLENOID outputs for each of the fire handles
PSXOutput Outputs[] = {
	PSXOutput(BACKLIGHT,gR8098ab),					// Foundation Board - Output 1 (0)
	PSXOutput(BACKLIGHT,gR8098ab),					// Foundation Board - Output 2 (1)
	PSXOutput(BLANKOUT,dimRelayK2a),					// Foundation Board - Output 3 (2)
	PSXOutput(BLANKOUT,dimRelayK2a),					// Foundation Board - Output 4 (3)
	PSXOutput(BMSLOWRIGHT,&FireArmFwd,nonDimC17),		// Foundation Board - Output 5 (4)
	PSXOutput(SIMPLE,&WingBtlLaLt,dimRelayK2a),			// Foundation Board - Output 6 (5)
	PSXOutput(BLANKOUT,dimRelayK2a),					// Foundation Board - Output 7 (6)
	PSXOutput(BLANKOUT,dimRelayK2a),					// Foundation Board - Output 8 (7)
	PSXOutput(BMSLOWRIGHT,&FireArmAft,nonDimC17),		// Output Board - Output 1 (8)
	PSXOutput(SIMPLE,&WingBtlLbLt,dimRelayK2a),			// Output Board - Output 2 (9)
	PSXOutput(SIMPLE,&WingBtlRaLt,dimRelayK2a),			// Output Board - Output 3 (10)
	PSXOutput(SIMPLE,&ApuBtlLt,dimRelayK2a),			// Output Board - Output 4 (11)
	PSXOutput(SIMPLE,&WingBtlRbLt,dimRelayK2a),			// Output Board - Output 5 (12)
	PSXOutput(BMSLOWRIGHT,&FireCargoDisch,nonDimC17),		// Output Board - Output 6 (13)
	PSXOutput(FIRELIGHT,&FireEng1,nonDimC358),			// Output Board - Output 7 (14)
	PSXOutput(FIRESOLENOID,&FireEng1,nonDimC358),		// Output Board - Output 8 (15)
	PSXOutput(FIRELIGHT,&FireEng2,nonDimC614),			// Output Board - Output 9 (16)
	PSXOutput(FIRESOLENOID,&FireEng2,nonDimC614),		// Output Board - Output 10 (17)
	PSXOutput(FIRELIGHT,&FireEng3,nonDimC358),			// Output Board - Output 11 (18)
	PSXOutput(FIRESOLENOID,&FireEng3,nonDimC358),		// Output Board - Output 12 (19)
	PSXOutput(FIRELIGHT,&FireEng4,nonDimC614),			// Output Board - Output 13 (20)
	PSXOutput(FIRESOLENOID,&FireEng4,nonDimC614),		// Output Board - Output 14 (21)
	PSXOutput(FIRELIGHT,&FireApu,nonDimC614),			// Output Board - Output 15 (22)
	PSXOutput(FIRESOLENOID,&FireApu,nonDimC614)			// Output Board - Output 16 (23)
};

//=======================================================================================================
//  SETUP - Runs once - intialises all items
//=======================================================================================================
void setup() {
  SETUP_INIT();                                                             // Essential - stop watchdog, begin SPI
  SETUP_NOTIFY();
  SETUP_SWITCH_INPUTS();                                                    // Setup Digital Switches and Arrays
  SETUP_DIGITAL_OUTPUTS();                                                  // Setup Digital Outputs and Arrays
  SETUP_NETWORKING();                                                       // Start PSX Ethernet client
  SETUP_WATCHDOG();                                                         // Enable watchdog timer to catch 'Hang'
}

//=======================================================================================================
//  MAIN LOOP - Loops continuously
//=======================================================================================================
void loop(){

	if (dataAvailable){
		CHECK_SYSTEM_COMMANDS {
			UPDATE_SYSTEM();
	     	CHECK_SIT_LOAD();
		}

		  // In the Q Code checks, update the lights and solenoids
		CHECK_QS {
			CHECK_LIGHT_VOLTAGES {UPDATE_LIGHTS();}
		     CHECK_DIMTEST_VOLTAGES {UPDATE_DIMTEST();}
		}

		CHECK_QI {
			if(qIndex==WingBtlLaLt){UPDATE_OUTPUT(5);}
			else if(qIndex==WingBtlLbLt){UPDATE_OUTPUT(9);}
			else if(qIndex==WingBtlRaLt){UPDATE_OUTPUT(10);}
			else if(qIndex==WingBtlRbLt){UPDATE_OUTPUT(12);}
			else if(qIndex==ApuBtlLt){UPDATE_OUTPUT(11);}
		}

		CHECK_QH {
			CHECK_DIMTEST_SWITCH {UPDATE_DIMTEST_SWITCH();}
			else if(qIndex==FireArmFwd){UPDATE_OUTPUT(4);}
			else if(qIndex==FireCargoDisch){UPDATE_OUTPUT(13);}
			else if(qIndex==FireArmAft){UPDATE_OUTPUT(8);}
			else if(qIndex==FireEng1){
				cachedHandle[ENG1]=atoi(qChars);
		   		UPDATE_OUTPUT(14);      // light
		   		UPDATE_OUTPUT(15);      // solenoid
		    	} else if(qIndex==FireEng2){
		    		cachedHandle[ENG2]=atoi(qChars);
//		    		cachedHandle[ENG2]=atoi(qChars);
		        	UPDATE_OUTPUT(16);      // light
		        	UPDATE_OUTPUT(17);      // solenoid

		     } else if(qIndex==FireEng3){
		     	cachedHandle[ENG3]=atoi(qChars);
		        	UPDATE_OUTPUT(18);      // light
		        	UPDATE_OUTPUT(19);      // solenoid
		     } else if(qIndex==FireEng4){
		     	cachedHandle[ENG4]=atoi(qChars);
		        	UPDATE_OUTPUT(20);      // light
		        	UPDATE_OUTPUT(21);      // solenoid
		     } else if(qIndex==FireApu){
		     	cachedHandle[ENGA]=atoi(qChars);
		      	UPDATE_OUTPUT(22);      // light
		      	UPDATE_OUTPUT(23);      // solenoid
		     }
		}

		CHECK_ADDON_COMMANDS();
		CLEANUP_NETWORK_DATA();
	}

	CHECK_DIGITAL_INPUTS();

	/**
	 * Manually check the input pins for the Fire handles.
	 * Required as the Switch values are greater than can be stored int he switch prototype.
	 */

	if(blockingFlag==false){
		if(generalInputFlag){
			int myState=MANUAL_GET_INPUT();

			// Engine 1
			if(INTERRUPT_PIN()==8){manualFireHandles(FireEng1, ENG1, (myState==1?1025:513));}
			else if(INTERRUPT_PIN()==9) {manualFireHandles(FireEng1, ENG1, (myState==1?129:257));}
			// Engine 2
			else if(INTERRUPT_PIN()==28) {manualFireHandles(FireEng2, ENG2, (myState==1?1025:513));}
			else if(INTERRUPT_PIN()==29) {manualFireHandles(FireEng2,ENG2, (myState==1?129:257));}
			// Engine 3
			else if(INTERRUPT_PIN()==32) {manualFireHandles(FireEng3, ENG3, (myState==1?1025:513));}
			else if(INTERRUPT_PIN()==33) {manualFireHandles(FireEng3, ENG3, (myState==1?129:257));}
			// Engine 4
			else if(INTERRUPT_PIN()==36) {manualFireHandles(FireEng4, ENG4, (myState==1?1025:513));}
			else if(INTERRUPT_PIN()==37) {manualFireHandles(FireEng4, ENG4, (myState==1?129:257));}
			// APU
			else if(INTERRUPT_PIN()==40) {manualFireHandles(FireApu, ENGA, (myState==1?1025:513));}
			else if(INTERRUPT_PIN()==41) {manualFireHandles(FireApu, ENGA, (myState==1?129:257));}

			generalInputFlag=false;
		}
	}

	UPDATE_DIGITAL_OUTPUTS();

	CHECK_FOR_NETWORK_DATA();
	RESET_WATCHDOG();
}

/**
 * Do Firehandles
 * The values that need to be sent for firehandles can exceed the size values that are available in
 * the default Switch types. As a result an out of band process is required to manually combine the
 * Switch value and the light values and return to PSX.
 *
 * @PARAM qvar - q code of handle
 * @PARAM engine - engine number 0 to 3, 4 is APU
 * @PARAM value - value of switch positions for this engine
 *
 *
 */
void manualFireHandles(uint16_t qvar, byte engine, uint16_t value){

	uint16_t _lightval=cachedHandle[engine];			// get the last recived light value from PSX
	uint16_t _valtosend=value;
	char _buffer[20];

	_lightval&=LIGHTMASK;							// Apply mask to keep all bits from the lights and solenoid
     _valtosend|=_lightval;

	sprintf_P(_buffer,PSTR("Qh%d=%d"),qvar,_valtosend);
     client.println((String)_buffer);

}
```

---

## PSXPower
*From: PSXPower.h*

Represents one MD&T or Lamp power circuit array received from PSX.

### Methods

- `void updatePower()` — Parse a semicolon-delimited voltage array from PSX into the circuit table.
  - Note: Reads from the global `qChars[]` buffer. Called by PSXCommon when Qs323 or Qs324 is received. Out-of-bounds tokens are silently ignored.
- `uint16_t getvoltage(byte circ)` — Return the clamped voltage for a circuit.
  - `circ`: 1-based circuit index (1–16 for MDT, 1–22 for Light).
  - Returns: Voltage clamped to 0–1000; returns 0 for out-of-range `circ.`
  - Note: Use getrawvoltage() to bypass the 1000-cap.
- `uint16_t getrawvoltage(byte circ)` — Return the raw (unclamped) voltage for a circuit.
  - `circ`: 1-based circuit index (1–16 for MDT, 1–22 for Light).
  - Returns: Raw voltage value as received from PSX; returns 0 for out-of-range `circ.`

### Example sketch: MIP_Main_Instrument_Panel.ino

```cpp
#include <Arduino.h>
#include <config.h>
//==========================================================================================================

// SimStack / Panel Info
// --------------------------
SIMSTACK_CODE(MIP); // 3 Numbers / Characters ONLY!                   // Unique on Network.  ** Used for MAC address ** can be letters / numbers
SIMSTACK_DESCRIPTION(MIP Main);                    	     		// Panel Description displayed in Router - AS SHORT AS POSSIBLE

SIMSTACK_IP(192,168,25,110);                                		// IP address of this SimStack
SERVER_IP(192,168,25,60);                                   		// IP of PSX Server
SERVER_PORT(10748);                                         		// Port of PSX Server

SIMSTACK_ADDON_INPUT_BOARDS(2);                         			// Number of INPUT addon boards - 1 to 4.  Do not include Foundation Board!
SIMSTACK_ADDON_OUTPUT_BOARDS(0);                            		// Number of OUTPUT addon boards - 1 to 7.  Do not include Foundation Board!

#define SWITCHES                                       		     // Include Switch code - Either Switches or CBs, not both!
#define LIGHTS                                         	 	     // Include Lights code
#define HARD_RESET_D6
#define NOTIFY_VARS
#define ANALOG
#define ROTENC
#define ROTENC_HALFSTEP

 /********************************************************************************************************
 *  CORE SYSTEM INCLUDES - DO NOT EDIT!                                                                  *
 *********************************************************************************************************
 *                                                                                                       *
 *  This must come AFTER the definitions above as they are referenced in the below                       *
 *  These are CRITICAL and must be included in all instances of code.                                    *
 *                                                                                                       */
 #include <SPI.h>                   // Required for many hardware interfaces                             *
 #include <Ethernet.h>              //                                                                   *
 #include <EthernetClient.h>        //                                                                   *
 #include <EEPROM.h>		      //														*
 #include <utility/w5100.h>         // Improve timeout on the ethernet //CHEWS UP 50 BYTES!!!!!          *
 #include <PSXCommon.h>             // Common functions for almost all PSX Code.                         *
 #include <PSXPower.h>              // Master Dim and Test                                               *
 #include <PSXMCP23S17.h>           //                                                                   *
 #include <PSXSwitch.h>             //                                                                   *
 #include <PSXAnalog.h>             //                                                                   *
 #include <PSXArray.h>              //                                                                   *
 #include <PSXInput.h>              //                                                                   *
 #include <PSXOutput.h>             //                                                                   *
 #include <Tlc5940.h>               //                                                                   *
 /*******************************************************************************************************/

QS_VAR_ARRAY {&MdtVoltages,&LtVoltages};
QI_VAR_ARRAY {};
QH_VAR_ARRAY {};

//==========================================================================================================
// INPUTS AND OUTPUTS
//==========================================================================================================

//  INPUTS - Digital - Switches, Encoders etc
// ---------------------------------------------------------------------------------------------------------

PSXSwitch Inputs[]= {                         		// Array to hold all inputs - index in array is input pin
    PSXSwitch(ROTARY,&SrceAdcCp,ON,0),				// Foundation Pin 1 - CAPT ADC Left
    //PSXSwitch(ROTARY,&SrceAdcCp,ON,2),			// Foundation Pin 2 - CAPT ADC Centre - NO ADC C
    PSXSwitch(BLANKIN),							// Foundation Pin 2 - IGNORED
    //PSXSwitch(ROTARY,&SrceAdcCp,ON,3),			// Foundation Pin 3 - CAPT ADC Right - NO ADC C
    PSXSwitch(ROTARY,&SrceAdcCp,ON,1),				// Foundation Pin 3 - CAPT ADC Right WITH NO ADC C
    PSXSwitch(ROTARY,&SrceFltDirCp,ON,0),			// Foundation Pin 4 - CAPT FLT DIR L
    PSXSwitch(ROTARY,&SrceFltDirCp,ON,1),			// Foundation Pin 5 - CAPT FLT DIR C
    PSXSwitch(ROTARY,&SrceFltDirCp,ON,2),			// Foundation Pin 6 - CAPT FLT DIR R
    PSXSwitch(ROTARY,&SrceIrsCp,ON,0),				// Foundation Pin 7 - CAPT IRS L
    PSXSwitch(ROTARY,&SrceIrsCp,ON,2),				// Foundation Pin 8 - CAPT IRS C
    PSXSwitch(ROTARY,&SrceIrsCp,ON,3),				// Foundation Pin 9 - CAPT IRS R
    PSXSwitch(ROTARY,&SrceIrsCp,ON,1),             	// Foundation Pin 10 - CAPT IRS AUTO
    PSXSwitch(ROTARY,&SrceEiuCp,ON,0),             	// Foundation Pin 11 - CAPT EIU L
    PSXSwitch(ROTARY,&SrceEiuCp,ON,1),             	// Foundation Pin 12 - CAPT EIU AUTO
    PSXSwitch(ROTARY,&SrceEiuCp,ON,2),             	// Foundation Pin 13 - CAPT EIU C
    PSXSwitch(ROTARY,&SrceEiuCp,ON,3),             	// Foundation Pin 14 - CAPT EIU R
    PSXSwitch(ROTARY,&SrceNavCp,ON,0),				// Foundation Pin 15 - FMC L
    PSXSwitch(ROTARY,&SrceNavCp,ON,1),				// Foundation Pin 16 (15) - FMC R
    PSXSwitch(ROTARY,&SrceNavCp,ON,2),				// Input Board 1, Pin 1 (16) - CDU L
    PSXSwitch(ROTARY,&SrceNavCp,ON,3),				// Input Board 1, Pin 2 - CDU R
    //PSXSwitch(ROTARY,&SrceAdcCp,ON,1),			// Input Board 1, Pin 3 - ADC Auto - NO ADC C
    PSXSwitch(ROTARY,&SrceAdcCp,ON,0),				// Input Board 1, Pin 3 - ADC C Sends ADC L - NO ADC C
    PSXSwitch(SIMPLE,&LwrCrtCp,BOTH,0,1),			// Input Board 1, Pin 4 - CAP LWR CRT EICAS PRI
    PSXSwitch(SIMPLE,&IndbCrtCp,BOTH,0,1),			// Input Board 1, Pin 5 - CAP INBD CRT EICAS
    PSXSwitch(SIMPLE,&IndbCrtCp,BOTH,2,1),			// Input Board 1, Pin 6 - CAP INBD CRT PFD
    PSXSwitch(SIMPLE,&LwrCrtCp,BOTH,2,1),			// Input Board 1, Pin 7 - CAP LWR CRT EICAS PFD
    PSXSwitch(ROTARY,&EiuEicas,ON,0),				// Input Board 1, Pin 8 - EIU SEL L
    PSXSwitch(ROTARY,&EiuEicas,ON,1),				// Input Board 1, Pin 9 - EIU SEL AUTO
    PSXSwitch(ROTARY,&EiuEicas,ON,2),				// Input Board 1, Pin 10 - EIU SEL C
    PSXSwitch(ROTARY,&EiuEicas,ON,3),				// Input Board 1, Pin 11 - EIU SEL R
    PSXSwitch(SIMPLE,&HdgTru,BOTH,1,0),				// Input Board 1, Pin 12 - HDG TRUE NORM
    PSXSwitch(SIMPLE,&EventRcd,ON,1),				// Input Board 1, Pin 13 - EVENT RCD
    PSXSwitch(SIMPLE,&FmcEicas,ON,1),				// Input Board 1, Pin 14 - FMC L
    PSXSwitch(SIMPLE,&FmcEicas,ON,0),				// Input Board 1, Pin 15 - FMC R
    PSXSwitch(SIMPLE,&LwrCrtFo,BOTH,2,1),			// Input Board 1, Pin 16 - FO LWR CRT EICAS PRI
    PSXSwitch(SIMPLE,&InbdCrtFo,BOTH,2,1),			// Input Board 1, Pin 17 (32) - FO INBD CRT EICAS
    PSXSwitch(SIMPLE,&InbdCrtFo,BOTH,0,1),			// Input Board 1, Pin 18 - FO INBD CRT PFD
    PSXSwitch(SIMPLE,&LwrCrtFo,BOTH,0,1),			// Input Board 1, Pin 19 - FO LWR CRT EICAS PFD
    //PSXSwitch(ROTARY,&SrceAdcFo,ON,3),			// Input Board 1, Pin 20 - FO ADC R - NO ADC C Send ADC R
    PSXSwitch(ROTARY,&SrceAdcFo,ON,1),				// Input Board 1, Pin 20 - FO ADC R
    PSXSwitch(ROTARY,&SrceAdcFo,ON,1),//2),				// Input Board 1, Pin 21 - FO ADC Auto - Send ADC R instead
    //PSXSwitch(ROTARY,&SrceAdcFo,ON,1),				// Input Board 1, Pin 22 - FO ADC C
    PSXSwitch(BLANKIN),							// Input Board 1, Pin 22 - IGNORED
    PSXSwitch(ROTARY,&SrceAdcFo,ON,0),				// Input Board 1, Pin 23 - FO ADC L
    PSXSwitch(ROTARY,&SrceFltDirFo,ON,2),			// Input Board 1, Pin 24 - FO FLT DIR R
    PSXSwitch(ROTARY,&SrceFltDirFo,ON,1),			// Input Board 1, Pin 25 - FO FLT DIR C
    PSXSwitch(ROTARY,&SrceFltDirFo,ON,0),			// Input Board 1, Pin 26 - FO FLT DIR L
    PSXSwitch(ROTARY,&SrceIrsFo,ON,3),				// Input Board 1, Pin 27 - FO IRS R
    PSXSwitch(ROTARY,&SrceIrsFo,ON,1),				// Input Board 1, Pin 28 - FO IRS AUTO
    PSXSwitch(ROTARY,&SrceIrsFo,ON,0),				// Input Board 1, Pin 29 - FO IRS C
    PSXSwitch(ROTARY,&SrceIrsFo,ON,2),             	// Input Board 1, Pin 30 - FO IRS L
    PSXSwitch(ROTARY,&SrceIrsFo,ON,0),				// Input Board 1, Pin 31 - BLANK
    PSXSwitch(ROTARY,&SrceIrsFo,ON,0),             	// Input Board 1, Pin 32 (47) - BLANK
    PSXSwitch(ROTARY,&SrceEiuFo,ON,3),             	// Input Board 2, Pin 1 - FO EIU R
    PSXSwitch(ROTARY,&SrceEiuFo,ON,2),             	// Input Board 2, Pin 2 - FO EIU AUTO
    PSXSwitch(ROTARY,&SrceEiuFo,ON,1),             	// Input Board 2, Pin 3 - FO EIU C
    PSXSwitch(ROTARY,&SrceEiuFo,ON,0),             	// Input Board 2, Pin 4 - FO EIU L
    PSXSwitch(ROTARY,&SrceNavFo,ON,3),				// Input Board 2, Pin 5 - FO FMC R
    PSXSwitch(SIMPLE,&SrceNavFo,BOTH,2,3),				// Input Board 2, Pin 6 - FO FMC L
    PSXSwitch(ROTARY,&SrceNavFo,ON,1),				// Input Board 2, Pin 7 - FO CDU R
    PSXSwitch(ROTARY,&SrceNavFo,ON,0),				// Input Board 2, Pin 8 - FO CDU C
    PSXSwitch(GENERAL_IN),						// Input Board 2, Pin 9 (56) - Capt Trim L Nose UP - See General Input Code
    PSXSwitch(GENERAL_IN),						// Input Board 2, Pin 10 - Capt Trim L Nose Down
    PSXSwitch(GENERAL_IN),						// Input Board 2, Pin 11 - Capt Trim R Nose Up
    PSXSwitch(GENERAL_IN),						// Input Board 2, Pin 12 (59) - Capt Trim R Nose Down
    PSXSwitch(SIMPLE,&ApDisc,BOTH,0,1),				// Input Board 2, Pin 13 - Capt Control Column AP Disc
    PSXSwitch(SIMPLE,&LcpPttCp,BOTH,1,0),			// Input Board 2, Pin 14 - Capt Column PTT
    PSXSwitch(BLANKIN),							// Input Board 2, Pin 15 - Blank
    PSXSwitch(BLANKIN),							// Input Board 2, Pin 16 (63) - Blank
    PSXSwitch(GENERAL_IN),						// Input Board 2, Pin 17 (64) - F/O Trim L Nose UP - See General Input Code
    PSXSwitch(GENERAL_IN),						// Input Board 2, Pin 18 - F/O Trim L Nose Down
    PSXSwitch(GENERAL_IN),						// Input Board 2, Pin 19 - F/O Trim R Nose Up
    PSXSwitch(GENERAL_IN),						// Input Board 2, Pin 20 - F/O Trim R Nose Down
    PSXSwitch(SIMPLE,&ApDisc,BOTH,0,1),				// Input Board 2, Pin 21 - F/O Control Column AP Disc
    PSXSwitch(SIMPLE,&LcpPttFo,BOTH,1,0),			// Input Board 2, Pin 22 - F/O Column PTT
    PSXSwitch(BLANKIN),							// Input Board 2, Pin 23 - IGNORED
    PSXSwitch(BLANKIN),							// Input Board 2, Pin 24 - IGNORED
    PSXSwitch(SIMPLE,&IsfdPushRst,BOTH,1,0),			// Input Board 2, Pin 25 - ISFD Baro RST Button
    PSXSwitch(SIMPLE,&IsfdPushMin,BOTH,1,0),			// Input Board 2, Pin 26 - ISFD Minus Button
    PSXSwitch(SIMPLE,&IsfdPushPlu,BOTH,1,0),			// Input Board 2, Pin 27 - ISFD Plus Button
    PSXSwitch(SIMPLE,&IsfdPushApp,ON,1),			// Input Board 2, Pin 28 - ISFD APP Button
    PSXSwitch(SIMPLE,&IsfdPushFred,ON,1),			// Input Board 2, Pin 29 - ISFD HP/IN Button
    PSXSwitch(ROTENC1,&TurnStbyBaro),				// Input Board 2, Pin 30 - ISFD Baro Rotary Enc
    PSXSwitch(ROTENC2,&TurnStbyBaro),				// Input Board 2, Pin 31 - ISFD Baro Rotary Enc
    PSXSwitch(SIMPLE,&IsfdPushStd,ON,1)				// Input Board 2, Pin 32 - ISFD Baro Push
};

//  INPUTS - ANALOG - Onboard
// ---------------------------------------------------------------------------------------------------------

	PSXAnalog onboardAnalog0(SCREEN,0,&EicasBrtLwrOuter); // Analog pin 0, LWR EICAS OUTER
	PSXAnalog onboardAnalog1(SCREEN,1,&EicasBrtLwrInner); // Analog pin 0, LWR EICAS OUTER
	PSXAnalog onboardAnalog2(SCREEN,2,&EicasBrtUpr); 	// Analog pin 0, LWR EICAS OUTER

//  OUTPUTS - Lights etc
// ---------------------------------------------------------------------------------------------------------

SET_OUTPUT_DEFAULTS();

PSXOutput Outputs[] = {							// Create array of outputs - index=pin
   //PSXOutput(BACKLIGHT,&MastWarnCp,gR7736)			// CAUTION
   PSXOutput(BACKLIGHT,gR7736),					//Foundation Output 1 - Captain Source Select Backlighting
   PSXOutput(BACKLIGHT,gR7736),					//Foundation Output 2 - Captain Display Transfer Backlighting
   PSXOutput(BACKLIGHT,gR7736),					//Foundation Output 3 - EICAS Control Panel - Backlighting
   PSXOutput(BACKLIGHT,gT102),					//Foundation Output 4 - FO Display Transfer Backlighting
   PSXOutput(BACKLIGHT,gT102),					//Foundation Output 5 - FO Source Select Backlighting
   PSXOutput(BACKLIGHT,gR7736)					//Foundation Output 6 - ISFD Backlighting
};

//==========================================================================================================
//  SETUP - Runs once - intialises all items
//==========================================================================================================
void setup() {
  SETUP_INIT();                                                             // Essential - stop watchdog, begin SPI
  SETUP_NOTIFY();
  SETUP_SWITCH_INPUTS();                                                    // Setup Digital Switches and Arrays
  SETUP_ANALOG_INPUTS();
  analog_AntiJitter=10;
  SETUP_DIGITAL_OUTPUTS();                                                  // Setup Digital Outputs and Arrays
  SETUP_NETWORKING();                                                       // Start PSX Ethernet client
  SETUP_WATCHDOG();                                                         // Enable watchdog timer to catch 'Hang'
}

//==========================================================================================================
//  MAIN LOOP - Loops continuously
//==========================================================================================================
void loop(){
  if (dataAvailable){                                                      // Flag - We have  Ethernet data - lets process!

    CHECK_SYSTEM_COMMANDS {                                                // Check for system commands and process (e.g. load1,2,3, id etc)
      UPDATE_SYSTEM();                                                     // Action any commands
      CHECK_SIT_LOAD();                                                    // If situation load just completed, initialise switch states
      //Other
    }

    CHECK_QS {    		                                             	// if a Qs received, process
      CHECK_LIGHT_VOLTAGES {UPDATE_LIGHTS();}
      CHECK_DIMTEST_VOLTAGES {UPDATE_DIMTEST();}
    }

    CHECK_QI {                                                       		// if a Qi received, process

    }

    CHECK_QH {                                                           	// if a Qh received, process
       CHECK_DIMTEST_SWITCH {UPDATE_DIMTEST_SWITCH();}                	// If Indicator Dim / Test changes, action - must be first in check

    }

    CHECK_ADDON_COMMANDS();                                          		// Process any "addon=" commands - do after Q codes for speed.
    CLEANUP_NETWORK_DATA();                                          		// Resets Ethernet, cleaning up any recieved data
  }

	CHECK_ANALOG_INPUT(onboardAnalog0);
	CHECK_ANALOG_INPUT(onboardAnalog1);
	CHECK_ANALOG_INPUT(onboardAnalog2);

  //INPUTS
  CHECK_DIGITAL_INPUTS();                                             	// Checks for interrupts on switches and encoders and action

  CHECK_ROTARY_ENCODER_TIMER{
  UPDATE_SINGLE_ROTARIES();
  }

  //CHECK_DEBOUNCE();

	// General input checks
	// -------------------
	if(generalInputFlag){

		// CAPT STAB TRIM Switches
		if(INTERRUPT_PIN()==56 || INTERRUPT_PIN()==57 || INTERRUPT_PIN()==58 || INTERRUPT_PIN()==59){
			updateCAPTTRIMSWITCH();
		}

		// FO STAB TRIM Switches
		if(INTERRUPT_PIN()==64 || INTERRUPT_PIN()==65 || INTERRUPT_PIN()==66 || INTERRUPT_PIN()==67){
			updateFOTRIMSWITCH();
		}
	generalInputFlag=false;
	}

  //OUTPUTS
  UPDATE_DIGITAL_OUTPUTS();                                                // if outputs (Lights etc) require updating, sends update

  //SYSTEM
  CHECK_FOR_NETWORK_DATA();      			                    		// GET NEXT ETHERNET STREAM
  RESET_WATCHDOG();                                                     	// Pat the WatchDog
}

// CAPT STAB TRIM - Check the position of each of the 4 switches and update PSX
void updateCAPTTRIMSWITCH(){
	uint16_t InputState=Chip[3].port();						// Gets the state of ALL inputs on this chip
	int TrimValue=0;
		if ((((InputState >> 8) & 1)==1)&&(((InputState >> 10) & 1)==1)){TrimValue=TrimValue+1;}
		if ((((InputState >> 9) & 1)==1)&&(((InputState >> 11) & 1)==1)){TrimValue=TrimValue-1;}
	client.print("Qh398=");
	client.println(TrimValue);

}

// FO STAB TRIM - Check the position of each of the 4 switches and update PSX
void updateFOTRIMSWITCH(){
	uint16_t InputState=Chip[4].port();						// Gets the state of ALL inputs on this chip
	int TrimValue=0;
		if ((((InputState >> 0) & 1)==1)&&(((InputState >> 2) & 1)==1)){TrimValue=TrimValue+1;}
		if ((((InputState >> 1) & 1)==1)&&(((InputState >> 3) & 1)==1)){TrimValue=TrimValue-1;}
	client.print("Qh399=");
	client.println(TrimValue);
}
```

---

## PSXSwitch
*From: PSXSwitch.h*

Switch, button, rotary switch, rotary encoder, and binary input for SimStack.

### Methods

- `bool getState()` — Return the current logical state of the switch.
  - Returns: `true` when the switch is ON (closed), `false` when OFF.
- `byte getType()` — Return the switch type constant.
  - Returns: One of the switch type constants (BIG, MCP, ROTENC1, etc.).
- `int getQCode()` — Return the current Q-code value.
  - Returns: Dereferenced value of the stored Q-code pointer.
- `const char* getString(uint16_t state, bool actualValue)` — Evaluate incoming MCP23S17 data and return a PSX Q-format string if a change occurred.
  - `state`: 16-bit port data from the MCP23S17 (or 9999 to force a state report).
  - `actualValue`: If `true,` return the current state even if unchanged.
  - Returns: PSX Q-string ("Qh\<n\>=\<v\>") if a value should be sent; "-1" otherwise.
  - Note: Handles EMBEDDED_LIGHT types by OR-ing the current light value from Outputs[]. Sets `rotEncFlag` for ROTENC1 types; sets `postProcessFlag` for STARTSWITCH.
- `const char* getRotEncString()` — Return a PSX rotary encoder Q-string when the send timer expires.
  - Returns: "Qh\<n\>=\<delta\>" where delta is the net encoder displacement since last call; "-1" if the displacement is zero (nothing to send).
  - Note: Resets internal increment/decrement accumulators after each call.
- `int8_t processRotEnc(uint16_t data)` — Process two rotary encoder pins using a Grey-code state machine.
  - `data`: 16-bit port data from the MCP23S17 (current pin states).
  - Returns: +1 for clockwise, -1 for counter-clockwise, 0 for no movement.
  - Note: Reads `intPin` (the first encoder pin index) from the global framework variable.
- `int8_t processBinary(uint16_t data)` — Decode two binary-coded switch pins into a 4-position index.
  - `data`: 16-bit port data from the MCP23S17.
  - Returns: Switch position 0–3 (state machine: 00=0, HIGH+LOW=1, HIGH+HIGH=2, LOW+HIGH=3).
  - Note: Used for OEM Boeing rotary switches (IRS, CAB ALT AUTO, Wiper) where two pins encode four positions in Grey code. Reads `intPin` from global state.
- `int getRotEncDelta()` — Return the raw accumulated rotary encoder delta and reset the accumulators.
  - Returns: Net displacement (positive = CW, negative = CCW) since last call.

### Example sketch: ELE_Electrical.ino

```cpp
#include <Arduino.h>
#include <config.h>
//==========================================================================================================

// SimStack / Panel Info
// --------------------------
SIMSTACK_CODE(ELE); // 3 Numbers / Characters ONLY!                   	// Unique on Network.  ** Used for MAC address ** can be letters / numbers
SIMSTACK_DESCRIPTION(OVHD Electrical Panel);         	                	// Panel Description displayed in Router - AS SHORT AS POSSIBLE

SIMSTACK_IP(192,168,25,140);                                             	// IP address of this SimStack  1.140
SERVER_IP(192,168,25,60);                                               	// IP of PSX Server
SERVER_PORT(10748);                                                     	// Port of PSX Server

SIMSTACK_ADDON_INPUT_BOARDS(1);                                         	// Number of INPUT addon boards - 1 to 4.  Do not include Foundation Board!
SIMSTACK_ADDON_OUTPUT_BOARDS(3);                                        	// Number of OUTPUT addon boards - 1 to 7.  Do not include Foundation Board!

#define SWITCHES                                       	                // Include Switch code - Either Switches or CBs, not both!
#define LIGHTS                                         	                // Include Lights code
#define HARD_RESET_D6
#define NOTIFY_VARS
 /********************************************************************************************************
 *  CORE SYSTEM INCLUDES - DO NOT EDIT!                                                                  *
 *********************************************************************************************************
 *                                                                                                       *
 *  This must come AFTER the definitions above as they are referenced in the below                       *                                                                             *
 *  These are CRITICAL and must be included in all instances of code.                                    *
 *                                                                                                       */
 #include <SPI.h>                   // Required for many hardware interfaces                             *
 #include <EEPROM.h>
 #include <Ethernet.h>              //                                                                   *
 #include <EthernetClient.h>        //                                                                   *
 #include <utility/w5100.h>         // Improve timeout on the ethernet //CHEWS UP 50 BYTES!!!!!          *
 #include <PSXCommon.h>             // Common functions for almost all PSX Code.                         *
 #include <PSXPower.h>              // Master Dim and Test                                               *
 #include <PSXMCP23S17.h>           //                                                                   *
 #include <PSXSwitch.h>             //                                                                   *
 #include <PSXArray.h>              //                                                                   *
 #include <PSXInput.h>              //                                                                   *
 #include <PSXOutput.h>             //                                                                   *
 #include <Tlc5940.h>               //                                                                   *
  /*******************************************************************************************************/

QS_VAR_ARRAY {&MdtVoltages,&LtVoltages};
QI_VAR_ARRAY {};
QH_VAR_ARRAY {&Battery,&UtilL,&UtilR,
			&ExtPow1,&ExtPow2,&ApuGen1,&ApuGen2,
			&GenCont1,&GenCont2,&GenCont3,&GenCont4,
		   	&BusTie1,&BusTie2,&BusTie3,&BusTie4,
		   	&DriveDisc1,&DriveDisc2,&DriveDisc3,&DriveDisc4
			};

//==========================================================================================================
// INPUTS AND OUTPUTS
//==========================================================================================================

//  INPUTS - Digital - Switches, Encoders etc
// ---------------------------------------------------------------------------------------------------------

PSXSwitch Inputs[]= {                        // Array to hold all inputs - index in array is input pin
    PSXSwitch(BIG,&ExtPow2,BOTH,1,0),		// Foundation Board Pin 1 EXT PWR 2
    PSXSwitch(ROTARY,&StbyPower,ON,0),		// Foundation Board Pin 2 STBY PWR OFF
    PSXSwitch(ROTARY,&StbyPower,ON,1),		// Foundation Board Pin 3 STBY PWR AUTO
    PSXSwitch(ROTARY,&StbyPower,ON,2),		// Foundation Board Pin 4 STBY PWR BATT
    PSXSwitch(BIG,&Battery,BOTH,1,0),		// Foundation Board Pin 5 BATTERY ON
    PSXSwitch(BIG,&DriveDisc1,BOTH,1,0),	// Foundation Board Pin 6 #1 DRIVE DISC
    PSXSwitch(BIG,&DriveDisc2,BOTH,1,0),	// Foundation Board Pin 7 #2 DRIVE DISC
    PSXSwitch(BIG,&DriveDisc3,BOTH,1,0),	// Foundation Board Pin 8 #3 DRIVE DISC
    PSXSwitch(BIG,&DriveDisc4,BOTH,1,0),	// Foundation Board Pin 9 #4 DRIVE DISC
    PSXSwitch(BIG,&ExtPow1,BOTH,1,0),		// Foundation Board Pin 10 EXT PWR 1
    PSXSwitch(BIG,&ApuGen1,BOTH,1,0),		// Foundation Board Pin 11 APU GEN 1
    PSXSwitch(BIG,&GenCont2,BOTH,1,0),		// Foundation Board Pin 12 #2 GEN CONT
    PSXSwitch(BIG,&BusTie2,BOTH,1,0),		// Foundation Board Pin 13 #2 BUS TIE AUTO
    PSXSwitch(BIG,&ApuGen2,BOTH,1,0),		// Foundation Board Pin 14  APU GEN 2
    PSXSwitch(BLANKIN),					// Foundation Board Pin 15
    PSXSwitch(BLANKIN),					// Foundation Board Pin 16
    PSXSwitch(BLANKIN),					// Input Board 1 Pin 1
    PSXSwitch(BLANKIN),					// Input Board 1 Pin 2
    PSXSwitch(BLANKIN),					// Input Board 1 Pin 3
    PSXSwitch(BLANKIN),					// Input Board 1 Pin 4
    PSXSwitch(BLANKIN),					// Input Board 1 Pin 5
    PSXSwitch(BLANKIN),					// Input Board 1 Pin 6
    PSXSwitch(BLANKIN),					// Input Board 1 Pin 7
    PSXSwitch(BLANKIN),					// Input Board 1 Pin 8
    PSXSwitch(BLANKIN),					// Input Board 1 Pin 9
    PSXSwitch(BLANKIN),					// Input Board 1 Pin 10
    PSXSwitch(BLANKIN),					// Input Board 1 Pin 11
    PSXSwitch(BLANKIN),					// Input Board 1 Pin 12
    PSXSwitch(BLANKIN),					// Input Board 1 Pin 13
    PSXSwitch(BLANKIN),					// Input Board 1 Pin 14
    PSXSwitch(BLANKIN),					// Input Board 1 Pin 15
    PSXSwitch(BLANKIN),					// Input Board 1 Pin 16
    PSXSwitch(BIG,&GenCont1,BOTH,1,0),		// Input Board 2 Pin 1 #1 GEN CONT ON
    PSXSwitch(BIG,&BusTie1,BOTH,1,0),		// Input Board 2 Pin 2 #1 BUS TIE AUTO
    PSXSwitch(BIG,&UtilL,BOTH,1,0),		// Input Board 2 Pin 3 L-UTILITY ON
    PSXSwitch(BIG,&GenCont3,BOTH,1,0),		// Input Board 2 Pin 4 #3 GEN CONT ON
    PSXSwitch(BIG,&BusTie3,BOTH,1,0),		// Input Board 2 Pin 5 #3 BUS TIE AUTO
    PSXSwitch(BIG,&UtilR,BOTH,1,0),		// Input Board 2 Pin 6 R-UTILITY ON
    PSXSwitch(BIG,&GenCont4,BOTH,1,0),		// Input Board 2 Pin 7 #4 GEN CONT ON
    PSXSwitch(BIG,&BusTie4,BOTH,1,0),		// Input Board 2 Pin 8 #4 BUS TIE AUTO
//    PSXSwitch(SIMPLE,&ApuStart,ON,1),		// Input Board 2 Pin 9 APU ON
//    PSXSwitch(SIMPLE,&ApuStart,OFF,0),		// Input Board 2 Pin 10 APU OFF
//    PSXSwitch(SIMPLE,&ApuStart,ON,2)		// Input Board 2 Pin 11 APU START
    PSXSwitch(BLANKIN),					// Input Board 2 Pin 9 Wired but not used! - Wire removed 21/07/2019
    PSXSwitch(BIG,&ApuStart,BOTH,1,0),		// Input Board 2 Pin 10 APU ON/OFF
    PSXSwitch(BIG,&ApuStart,BOTH,2,1)		// Input Board 2 Pin 11 APU START
};

//  OUTPUTS - Lights etc
// ---------------------------------------------------------------------------------------------------------

SET_OUTPUT_DEFAULTS();

PSXOutput Outputs[] = {                                     // Create array of outputs - index=pin
    PSXOutput(BACKLIGHT,gT40),    			 			//0 Foundation Pin 1 - 5V ON Light Backlighting
    PSXOutput(BACKLIGHT,gT40),     					//1 Foundation Pin 2 - 5V ON Light Backlighting
    PSXOutput(BACKLIGHT,gT40),     					//2 Foundation Pin 3 - 5V Panel Backlighting
    PSXOutput(BACKLIGHT,gT40),     					//3 Foundation Pin 4 - 5V Panel Backlighting
    PSXOutput(BACKLIGHT,gT40),				     		//4 Foundation Pin 5 -
    PSXOutput(BACKLIGHT,gT40),   						//5 Foundation Pin 6 -
    PSXOutput(BACKLIGHT,gT40),   				 		//6 Foundation Pin 7 -
    PSXOutput(BACKLIGHT,gT40),   						//7 Foundation Pin 8 -
    PSXOutput(BMSLOWRIGHT,&Battery,dimRelayK2a),   		//8 Output 1 Pin 1 - Battery OFF
    PSXOutput(BMSUPLEFT,&ExtPow1,extAvailTest1),   		//9 Output 1 Pin 2 - Ext Power 1 AVAIL
    PSXOutput(BMSLOWRIGHT,&ExtPow1,extAvailTest1),   		//10 Output 1 Pin 3 - Ext Power 1 ON
    PSXOutput(BMSUPLEFT,&ApuGen1,dimRelayK2a),     		//11 Output 1 Pin 4 - APU Gen 1 AVAIL
    PSXOutput(BMSLOWRIGHT,&ApuGen1,dimRelayK2a),     		//12 Output 1 Pin 5 - APU Gen 1 ON
    PSXOutput(BMSLOWRIGHT,&DriveDisc2,dimRelayK2a),		//13 Output 1 Pin 6 - Gen 2 Drive DISC
    PSXOutput(BMSLOWRIGHT,&GenCont2,dimRelayK2a),			//14 Output 1 Pin 7 - Gen 2 OFF
    PSXOutput(BMSLOWRIGHT,&BusTie2,dimRelayK2a),			//15 Output 1 Pin 8 - Bus 2 ISLN
    PSXOutput(BMSLOWRIGHT,&DriveDisc4,dimRelayK2a),		//16 Output 1 Pin 9 - Gen 4 Drive DISC
    PSXOutput(BMSLOWRIGHT,&GenCont4,dimRelayK2a),			//17 Output 1 Pin 10 - Gen 4 OFF
    PSXOutput(BMSLOWRIGHT,&BusTie4,dimRelayK2a),			//18 Output 1 Pin 11 - Bus 4 ISLN
    PSXOutput(BMSLOWRIGHT,&DriveDisc3,dimRelayK2a),   		//19 Output 1 Pin 12 - Gen 3 Drive DISC
    PSXOutput(BMSLOWRIGHT,&GenCont3,dimRelayK2a),   		//20 Output 1 Pin 13 - Gen 3 OFF
    PSXOutput(BMSLOWRIGHT,&BusTie3,dimRelayK2a),   		//21 Output 1 Pin 14 - Sys 3 ISLN
    PSXOutput(BACKLIGHT,gT40),     					//22 Output 1 Pin 15 -
    PSXOutput(BACKLIGHT,gT40), 				  		//23 Output 1 Pin 16 -
    PSXOutput(BACKLIGHT,gT40),  						//24 Output 2 Pin 1 -
    PSXOutput(BMSLOWRIGHT,&ExtPow2,extAvailTest2),		//25 Output 2 Pin 2 - Ext Power 2 ON
    PSXOutput(BMSUPLEFT,&ApuGen2,dimRelayK2a),    		//26 Output 2 Pin 3 - APU Gen 2 AVAIL
    PSXOutput(BMSLOWRIGHT,&ApuGen2,dimRelayK2a),   		//27 Output 2 Pin 4 - APU Gen 2 ON
    PSXOutput(BMSLOWRIGHT,&UtilL,dimRelayK2a),     		//28 Output 2 Pin 5 - Util Left OFF
    PSXOutput(BMSLOWRIGHT,&UtilR,dimRelayK2a),  	 		//29 Output 2 Pin 6 - Util Right OFF
    PSXOutput(BMSUPLEFT,&ExtPow2,extAvailTest2),  		//30 Output 2 Pin 7 - Ext Power 2 AVAIL
    PSXOutput(BACKLIGHT,gT40),   						//31 Output 2 Pin 8 -
    PSXOutput(BMSLOWRIGHT,&DriveDisc1,dimRelayK2a),   		//32 Output 1 Pin 9 - Gen 1 Drive DISC
    PSXOutput(BMSLOWRIGHT,&GenCont1,dimRelayK2a),   		//33 Output 1 Pin 10 - Gen 1 OFF
    PSXOutput(BMSLOWRIGHT,&BusTie1,dimRelayK2a)   		//34 Output 1 Pin 11 - Bus 1 ISLN

};

//==========================================================================================================
//  SETUP - Runs once - intialises all items
//==========================================================================================================
void setup() {
	SETUP_INIT();                                                     	// Essential - stop watchdog, begin SPI
	SETUP_NOTIFY();
	SETUP_SWITCH_INPUTS();                                                // Setup Digital Switches and Arrays
	SETUP_DIGITAL_OUTPUTS();                                              // Setup Digital Outputs and Arrays
	SETUP_NETWORKING();                                                   // Start PSX Ethernet client
	SETUP_WATCHDOG();                                                     // Enable watchdog timer to catch 'Hang'
}

//==========================================================================================================
//  MAIN LOOP - Loops continuously
//==========================================================================================================
void loop(){
	if (dataAvailable){                                                   // Flag - We have  Ethernet data - lets process!

		CHECK_SYSTEM_COMMANDS {                                      	// Check for system commands and process (e.g. load1,2,3, id etc)
			UPDATE_SYSTEM();                                            // Action any commands
			CHECK_SIT_LOAD();                                           // If situation load just completed, initialise switch states (and send)
			//Other
		}

		CHECK_QS {    		                                           	// if a Qs received, process
			CHECK_LIGHT_VOLTAGES {UPDATE_LIGHTS();}
			CHECK_DIMTEST_VOLTAGES {UPDATE_DIMTEST();}
		}

		CHECK_QI {                                                       // if a Qi received, process
		}

		CHECK_QH {                                                       // if a Qh received, process
			CHECK_DIMTEST_SWITCH {UPDATE_DIMTEST_SWITCH();}             // If Indicator Dim / Test changes, action - must be first in check
			else if(qIndex==ExtPow1){
			UPDATE_OUTPUT(9);
			UPDATE_OUTPUT(10);}
			else if(qIndex==ApuGen1){
			UPDATE_OUTPUT(11);
			UPDATE_OUTPUT(12);}
			else if(qIndex==ExtPow2){
			UPDATE_OUTPUT(30);
			UPDATE_OUTPUT(25);}
			else if(qIndex==ApuGen2){
			UPDATE_OUTPUT(27);
			UPDATE_OUTPUT(26);}
			else if(qIndex==DriveDisc4)   {UPDATE_OUTPUT(16);}
			else if(qIndex==GenCont4)   {UPDATE_OUTPUT(17);}
			else if(qIndex==BusTie4)   {UPDATE_OUTPUT(18);}
			else if(qIndex==DriveDisc3)   {UPDATE_OUTPUT(19);}
			else if(qIndex==GenCont3)   {UPDATE_OUTPUT(20);}
			else if(qIndex==BusTie3)   {UPDATE_OUTPUT(21);}
			else if(qIndex==DriveDisc2)   {UPDATE_OUTPUT(13);}
			else if(qIndex==GenCont2)   {UPDATE_OUTPUT(14);}
			else if(qIndex==BusTie2)   {UPDATE_OUTPUT(15);}
			else if(qIndex==DriveDisc1)   {UPDATE_OUTPUT(32);}
			else if(qIndex==GenCont1)   {UPDATE_OUTPUT(33);}
			else if(qIndex==BusTie1)   {UPDATE_OUTPUT(34);}
			else if(qIndex==Battery)   {UPDATE_OUTPUT(8);}
			else if(qIndex==UtilR)   {UPDATE_OUTPUT(29);}
			else if(qIndex==UtilL)   {UPDATE_OUTPUT(28);}

		}

		CHECK_ADDON_COMMANDS();                                        	// Process any "addon=" commands - do after Q codes for speed.
		CLEANUP_NETWORK_DATA();                                          // Resets Ethernet, cleaning up any recieved data
	}

	CHECK_DIGITAL_INPUTS();                                               // Checks for interrupts on switches and encoders and action
	UPDATE_DIGITAL_OUTPUTS();                                             // if outputs (Lights etc) require updating, sends update

	CHECK_FOR_NETWORK_DATA();      			                     	// GET NEXT ETHERNET STREAM
	RESET_WATCHDOG();                                                     // Pat the WatchDog
}
```

---

## ProSimA320Keypad
*From: ProSimA320Keypad.h*

OEM A320 CDU keypad driver: 9×8 matrix scan + ProSim Q-protocol output.

### Methods

- `void initKeypad(PSXMCP23S17 *myChip)` — Initialise the MCP23S17 chip for keypad scanning.
  - `myChip`: Pointer to the PSXMCP23S17 instance assigned to the CDU.
  - Note: Configures Bank B as outputs, sets all rows low, disables Bank B interrupts, and configures D6 (PORTD bit 6) as output driven low for the 9th matrix row.
- `void updateCduKeypress(PSXMCP23S17 *myChip)` — Scan the matrix and transmit a press/release event for any key change.
  - `myChip`: Pointer to the same PSXMCP23S17 instance passed to initKeypad().
  - Note: Call on MCP23S17 INT. SPI scan guarded by SREG/cli critical section. Sends Qh<keyVar>=1 on press, Qh<keyVar>=0 on release.
- `void checkClrKey()` — Check whether CLR has been held long enough to send a scratchpad clear.
  - Note: If CLR held >3.5 s, sends one Qh<clearLineVar>=1 command. (A320 sends one command; 737 ProSimKeypad sends 24.)

### Example sketch: cdua320.ino

```cpp
#include <SPI.h>
#include <PSXMCP23S17.h>
#include <ProSimA320Keypad.h>
#include <EthernetClient.h>

PSXMCP23S17      CduChip(0);   ///< MCP23S17 at SPI address 0 for CDU1.
ProSimA320Keypad cdu(0);       ///< CDU1 keypad (cduMap index 0).

void setup() {
    SETUP_INIT();
    cdu.initKeypad(&CduChip);
    SETUP_NETWORKING();
    SETUP_WATCHDOG();
}

void loop() {
    if (dataAvailable) {
        cdu.updateCduKeypress(&CduChip);
    }
    cdu.checkClrKey();
    RESET_WATCHDOG();
}
```

---

## ProSimKeypad
*From: ProSimKeypad.h*

OEM CDU keypad driver for ProSim 737 host — 9×8 MCP23S17 matrix scan.

### Methods

- `void initKeypad(PSXMCP23S17 *myChip)` — Initialise the MCP23S17 chip for keypad scanning.
  - `myChip`: Pointer to the PSXMCP23S17 instance assigned to the CDU.
  - Note: Configures Bank B as outputs (row drive), sets all rows low, disables Bank B interrupts, and initialises the 9th-row GPIO. AVR: DDRD/PORTD for D6. STM32: CDU_ROW9_PIN via pinMode/digitalWrite.
- `*       SPI scan is guarded by a critical section(AVR: SREG/cli()` — Scan the matrix and transmit a press/release event for any key change.
  - `myChip`: Pointer to the same PSXMCP23S17 instance passed to initKeypad().
  - Note: Call from the interrupt handler or loop() on MCP23S17 INT assertion.
- `void updateCduKeypress(PSXMCP23S17 *myChip)` — Scan the matrix and transmit a press/release event for any key change.
  - `myChip`: Pointer to the same PSXMCP23S17 instance passed to initKeypad().
  - Note: Call from the interrupt handler or loop() on MCP23S17 INT assertion. SPI scan is guarded by a critical section (AVR: SREG/cli(); STM32: PRIMASK). Sends `Qh<keyVar>=1` on press, `Qh<keyVar>=0` on release. CLR press starts the clearKeyFlag/clrTimer hold-down timer checked by checkClrKey().
- `void checkClrKey()` — Check whether CLR has been held long enough to send scratchpad clear commands.
  - Note: Call periodically from loop(). If CLR has been held >3.5 s, sends 24 `Qh<clearLineVar>=1` commands to erase the 737 scratchpad (24 characters).

### Example sketch: cdu737.ino

```cpp
#include <SPI.h>
#include <PSXMCP23S17.h>
#include <ProSimKeypad.h>
#include <EthernetClient.h>

PSXMCP23S17  CduChip(0);     ///< MCP23S17 at SPI address 0 for CDU1.
ProSimKeypad cdu(0);         ///< CDU1 keypad (cduMap index 0).

void setup() {
    SETUP_INIT();
    cdu.initKeypad(&CduChip);
    SETUP_NETWORKING();
    SETUP_WATCHDOG();
}

void loop() {
    if (dataAvailable) {
        cdu.updateCduKeypress(&CduChip);
    }
    cdu.checkClrKey();
    RESET_WATCHDOG();
}
```

---

## Rotary
*From: rotary.h*

### Methods

- `unsigned char process()`

---

## SPIClass
*From: SPI.h*

### Methods

- `inline static byte transfer(byte _data)`
- `inline static void attachInterrupt()`
- `inline static void detachInterrupt()`
- `static void begin()`
- `static void end()`
- `static void setBitOrder(uint8_t)`
- `static void setDataMode(uint8_t)`
- `static void setClockDivider(uint8_t)`

---

## SPIClass
*From: SPI.h*

### Methods

- `static void begin()`
- `static void usingInterrupt(uint8_t interruptNumber)`
- `static void notUsingInterrupt(uint8_t interruptNumber)`
- `asm volatile("nop")` — The following NOP introduces a small delay that can prevent the wait loop form iterating when running at the maximum speed. This gives about 10% more speed, even if it seems counter-intuitive. At lower speeds it is unnoticed.
- `asm volatile("nop")`
- `asm volatile("nop")`
- `asm volatile("nop")`
- `asm volatile("nop")`
- `static void end()`

### Public Variables

- `uint8_t sreg`
- `return SPDR`
- `uint8_t in`
- `uint8_t sreg`

---

## SSTimer
*From: PSXCommon.h*

Lightweight non-blocking millisecond countdown timer.

### Methods

- `bool expired()` — Return `true` if the timeout has elapsed; resets the timer automatically.
- `void reset()` — Restart the timer from the current time (also called automatically by `expired()).`

### Example sketch: LTS_LightPanel.ino

```cpp
#include <Arduino.h>
#include <config.h>
//==========================================================================================================

// SimStack / Panel Info
// --------------------------
SIMSTACK_CODE(LTS); // 3 Numbers / Characters ONLY!                   // Unique on Network.  ** Used for MAC address ** can be letters / numbers
SIMSTACK_DESCRIPTION(OVHD Light Panel);	                   	        	// Panel Description displayed in Router - AS SHORT AS POSSIBLE

SIMSTACK_IP(192,168,25,143);                                		// IP address of this SimStack
SERVER_IP(192,168,25,60);                                   		// IP of PSX Server
SERVER_PORT(10748);                                         		// Port of PSX Server

SIMSTACK_ADDON_INPUT_BOARDS(0);                         			// Number of INPUT addon boards - 1 to 4.  Do not include Foundation Board!
SIMSTACK_ADDON_OUTPUT_BOARDS(0);                            		// Number of OUTPUT addon boards - 1 to 7.  Do not include Foundation Board!

#define SWITCHES                                       		     // Include Switch code - Either Switches or CBs, not both!
#define LIGHTS                                         	 	     // Include Lights code
#define DEBOUNCE
#define HARD_RESET_D6
#define NOTIFY_VARS
#define ANALOG

 /********************************************************************************************************
 *  CORE SYSTEM INCLUDES - DO NOT EDIT!                                                                  *
 *********************************************************************************************************
 *                                                                                                       *
 *  This must come AFTER the definitions above as they are referenced in the below                       *
 *  These are CRITICAL and must be included in all instances of code.                                    *
 *                                                                                                       */
 #include <SPI.h>                   // Required for many hardware interfaces                             *
 #include <Ethernet.h>              //                                                                   *
 #include <EthernetClient.h>        //                                                                   *
 #include <EEPROM.h>		      //														*
 #include <utility/w5100.h>         // Improve timeout on the ethernet //CHEWS UP 50 BYTES!!!!!          *
 #include <PSXCommon.h>             // Common functions for almost all PSX Code.                         *
 #include <PSXPower.h>              // Master Dim and Test                                               *
 #include <PSXMCP23S17.h>           //                                                                   *
 #include <PSXSwitch.h>             //                                                                   *
 #include <PSXAnalog.h>             //                                                                   *
 #include <PSXArray.h>              //                                                                   *
 #include <PSXInput.h>              //                                                                   *
 #include <PSXOutput.h>             //                                                                   *
 #include <Tlc5940.h>               //                                                                   *
 /*******************************************************************************************************/

QS_VAR_ARRAY {&MdtVoltages,&LtVoltages};
QI_VAR_ARRAY {};
QH_VAR_ARRAY {&LtIndTest};

//==========================================================================================================
// INPUTS AND OUTPUTS
//==========================================================================================================

//  INPUTS - Digital - Switches, Encoders etc
// ---------------------------------------------------------------------------------------------------------

PSXSwitch Inputs[]= {								// Array to hold all inputs - index in array is input pin
    PSXSwitch(SIMPLE,&LtStorm,BOTH,1,0),				// Foundation Pin 1 - Beacon 1
    PSXSwitch(SIMPLE,&LtLandOubL,BOTH,1,0),				// Foundation Pin 2 - Landing Light LEFT OUTBOARD
    PSXSwitch(SIMPLE,&LtLandOubR,BOTH,1,0),				// Foundation Pin 3 - Landing Light RIGHT OUTBOARD
    PSXSwitch(SIMPLE,&LtLandInbL,BOTH,1,0),				// Foundation Pin 4 - Landing Light RIGHT INBOARD
    PSXSwitch(SIMPLE,&LtLandInbR,BOTH,1,0),				// Foundation Pin 5 - Landing Light LEFT INBOARD
    PSXSwitch(SIMPLE,&LtRwyTurnL,BOTH,1,0),				// Foundation Pin 6 - Runway Turn-off KEFT
    PSXSwitch(SIMPLE,&LtRwyTurnR,BOTH,1,0),				// Foundation Pin 7 - Runway Turn-off RIGHT
    PSXSwitch(SIMPLE,&LtTaxi,BOTH,1,0),					// Foundation Pin 8 - Taxi Light
    PSXSwitch(SIMPLE,&LtBeacon,BOTH,-1,0),				// Foundation Pin 9 - Beacon BOTH
    PSXSwitch(SIMPLE,&LtBeacon,BOTH,1,0),				// Foundation Pin 10 - Beacon LWR
    PSXSwitch(SIMPLE,&LtNav,BOTH,1,0),					// Foundation Pin 11 - Nav Light
    PSXSwitch(SIMPLE,&LtStrobe,BOTH,1,0),				// Foundation Pin 12 - Strobe Light
    PSXSwitch(SIMPLE,&LtWing,BOTH,1,0),					// Foundation Pin 13 - Wing Light
    PSXSwitch(SIMPLE,&LtLogo,BOTH,1,0),					// Foundation Pin 14 - Logo Light
    PSXSwitch(SIMPLE,&LtIndTest,BOTH,-1,0),				// Foundation Pin 15 - AP Disc
    PSXSwitch(SIMPLE,&LtIndTest,BOTH,1,0)				// Foundation Pin 16 - AP Disc
};

//  INPUTS - ANALOG - Onboard
// ---------------------------------------------------------------------------------------------------------

	PSXAnalog onboardAnalog0(LIGHT,0,&LtOvhd); 			// Analog pin 0, OVHD DIMMER
	PSXAnalog onboardAnalog1(LIGHT,1,&LtGlrshPanel); 		// Analog pin 1, GLARESHIELD OUTER
	PSXAnalog onboardAnalog2(LIGHT,2,&LtGlrshFlood); 		// Analog pin 2, GLARESHIELD INNER
	PSXAnalog onboardAnalog3(LIGHT,3,&LtDome); 			// Analog pin 3, DOME LIGHT
	PSXAnalog onboardAnalog4(LIGHT,4,&LtAislePanel); 		// Analog pin 4, AISLE INNER
	PSXAnalog onboardAnalog5(LIGHT,5,&LtAisleFlood); 		// Analog pin 5, AISLE OUTER

//  OUTPUTS - Lights etc
// ---------------------------------------------------------------------------------------------------------

SET_OUTPUT_DEFAULTS();

PSXOutput Outputs[] = {                                    	// Create array of outputs - index=pin
	PSXOutput(BACKLIGHT,gR8098ab),					//Foundation Output 1 - LH Lighting Backlight
	PSXOutput(BACKLIGHT,gT40),						//Foundation Output 2 - CTR Lighting Backlight
	PSXOutput(BACKLIGHT,gR8098ab)						//Foundation Output 3 - RH Lighting Backlight
};

//==========================================================================================================
//  SETUP - Runs once - intialises all items
//==========================================================================================================
void setup() {
  SETUP_INIT();                                                             // Essential - stop watchdog, begin SPI
  SETUP_NOTIFY();
  SETUP_SWITCH_INPUTS();                                                    // Setup Digital Switches and Arrays
  SETUP_ANALOG_INPUTS();
  analog_AntiJitter=192;
  SETUP_DIGITAL_OUTPUTS();                                                  // Setup Digital Outputs and Arrays
  SETUP_NETWORKING();                                                       // Start PSX Ethernet client
  SETUP_WATCHDOG();                                                         // Enable watchdog timer to catch 'Hang'
}

//==========================================================================================================
//  MAIN LOOP - Loops continuously
//==========================================================================================================
void loop(){
  if (dataAvailable){                                                      // Flag - We have  Ethernet data - lets process!

    CHECK_SYSTEM_COMMANDS {                                                // Check for system commands and process (e.g. load1,2,3, id etc)
      UPDATE_SYSTEM();                                                     // Action any commands
      CHECK_SIT_LOAD();                                                    // If situation load just completed, initialise switch states
      //Other
    }

    CHECK_QS {    		                                             	// if a Qs received, process
      CHECK_LIGHT_VOLTAGES {UPDATE_LIGHTS();}
      CHECK_DIMTEST_VOLTAGES {UPDATE_DIMTEST();}
    }

    CHECK_QI {                                                       		// if a Qi received, process
    }

    CHECK_QH {                                                           	// if a Qh received, process
       CHECK_DIMTEST_SWITCH {UPDATE_DIMTEST_SWITCH();}                	// If Indicator Dim / Test changes, action - must be first in check
    }

    CHECK_ADDON_COMMANDS();                                          		// Process any "addon=" commands - do after Q codes for speed.
    CLEANUP_NETWORK_DATA();                                          		// Resets Ethernet, cleaning up any recieved data
  }
	CHECK_ANALOG_INPUT(onboardAnalog0);
	CHECK_ANALOG_INPUT(onboardAnalog1);
	CHECK_ANALOG_INPUT(onboardAnalog2);
	CHECK_ANALOG_INPUT(onboardAnalog3);
	CHECK_ANALOG_INPUT(onboardAnalog4);
	CHECK_ANALOG_INPUT(onboardAnalog5);

  //INPUTS
  CHECK_DIGITAL_INPUTS();                                             	// Checks for interrupts on switches and encoders and action
  CHECK_DEBOUNCE();

  //OUTPUTS
  UPDATE_DIGITAL_OUTPUTS();                                                // if outputs (Lights etc) require updating, sends update

  //SYSTEM
  CHECK_FOR_NETWORK_DATA();      			                    		// GET NEXT ETHERNET STREAM
  RESET_WATCHDOG();                                                     	// Pat the WatchDog
}

void checkAisle(){
	if(ANALOG_CHANGED(onboardAnalog4)!=9999){
	long outnum=onboardAnalog4.getQvalue();

	String outstring="Qh";
	outstring+=LtAislePanel;
	outstring+="=";

	outnum=outnum/10;
	if (outnum>90){ outnum=100;}
	if(outnum<10){ outnum=0;}
	outnum=outnum*4713/100;
	if(outnum>4000){outnum=4713;}
	if(outnum<800){outnum=0;}

	client.print(outstring);
	client.println(outnum);

	//work out range
	}
}
```

---

## SimARINCBus
*From: SimARINCBus.h*

ARINC 429 bus interface for the SimStack Teensy 4.0 daughter-board adapter.

### Public Variables

- `uint8_t cmd`
- `return true`
- `return false`
- `unsigned long outData`
- `unsigned long outData`
- `unsigned long outData`
- `unsigned long outData`
- `uint8_t savedSPCR`
- `uint8_t savedSPSR`
- `uint8_t oldSREG`
- `uint8_t val`
- `uint16_t outword`
- `uint8_t oldSREG`
- `return outword`
- `long word`
- `uint8_t cmdWord`
- `uint8_t oldSREG`
- `uint8_t savedSPCR`
- `uint8_t savedSPSR`
- `unsigned long word`
- `uint8_t oldSREG`
- `uint8_t savedSPCR`
- `uint8_t savedSPSR`
- `return word`
- `uint8_t cmdWord`
- `uint8_t oldSREG`
- `uint8_t outbyte`
- `uint8_t savedSPCR`
- `uint8_t savedSPSR`
- `return outbyte`

### Example sketch: PRT_Printer.ino

```cpp
#include <Arduino.h>
#include <config.h>
//==========================================================================================================

// SimStack / Panel Info
// --------------------------
SIMSTACK_CODE(PRT); // 3 Numbers / Characters ONLY!                   	// Unique on Network.  ** Used for MAC address ** can be letters / numbers
SIMSTACK_DESCRIPTION(OEM Printer);                   	        			// Panel Description displayed in Router - AS SHORT AS POSSIBLE

SIMSTACK_IP(192,168,5,137);                               				// IP address of this SimStack
SERVER_IP(192,168,5,50);                                  				// IP of PSX Server
SERVER_PORT(10748);                                         			// Port of PSX Server

SIMSTACK_ADDON_INPUT_BOARDS(0);                                         	// Number of INPUT addon boards - 1 to 4.  Do not include Foundation Board!
SIMSTACK_ADDON_OUTPUT_BOARDS(0);                                        	// Number of OUTPUT addon boards - 1 to 7.  Do not include Foundation Board!

#define SWITCHES                                       	               // Include Switch code - Either Switches or CBs, not both!
#define LIGHTS                                         	               // Include Lights code
#define NOTIFY_VARS

//#define DEBUG

 /********************************************************************************************************
 *  CORE SYSTEM INCLUDES - DO NOT EDIT!                                                                  *
 *********************************************************************************************************
 *                                                                                                       *
 *  This must come AFTER the definitions above as they are referenced in the below                       *
 *  These are CRITICAL and must be included in all instances of code.                                    *
 *                                                                                                       */
 #include <EEPROM.h>
 #include <SPI.h>                   // Required for many hardware interfaces                             *
 #include <Ethernet.h>              //                                                                   *
 #include <EthernetClient.h>        //                                                                   *
 #include <utility/w5100.h>         // Improve timeout on the ethernet //CHEWS UP 50 BYTES!!!!!          *
 #include <PSXCommon.h>             // Common functions for almost all PSX Code.                         *
 #include <PSXPower.h>              // Master Dim and Test                                               *
 #include <PSXMCP23S17.h>           //                                                                   *
 #include <PSXSwitch.h>             //                                                                   *
 #include <PSXArray.h>              //                                                                   *
 #include <PSXInput.h>              //                                                                   *
 #include <PSXOutput.h>             //                                                                   *
 #include <Tlc5940.h>               //                                                                   *
 /*******************************************************************************************************/
/*******************************************************************************************************/

#include <ARINCBits.h>
#include <SimARINCBus.h>
#include <ARINCWord.h>

QS_VAR_ARRAY {&MdtVoltages,&LtVoltages};
QI_VAR_ARRAY {&PrinterStat,&AirconSources};
QH_VAR_ARRAY {};

//==========================================================================================================
// INPUTS AND OUTPUTS
//==========================================================================================================

//  INPUTS - Digital - Switches, Encoders etc
// ---------------------------------------------------------------------------------------------------------

PSXSwitch Inputs[]= {                         // Array to hold all inputs - index in array is input pin
	PSXSwitch(BIG,&HydEng1,BOTH,0,1),		// Chip 0 pin 1 Not Connected
	PSXSwitch(BIG,&HydEng1,BOTH,0,1),		// Chip 0 pin 2
	PSXSwitch(ROTARY,&HydDem1,ON,1),		// Chip 0 pin 3
	PSXSwitch(ROTARY,&HydDem1,ON,2),		// Chip 0 pin 4
	PSXSwitch(ROTARY,&HydDem1,ON,3),		// Chip 0 pin 5
	PSXSwitch(ROTARY,&HydDem2,ON,2),		// Chip 0 pin 6
	PSXSwitch(BIG,&HydEng2,BOTH,0,1),		// Chip 0 pin 7
	PSXSwitch(ROTARY,&HydDem2,ON,1),		// Chip 0 pin 8
	PSXSwitch(ROTARY,&HydDem2,ON,3),		// Chip 0 pin 9
	PSXSwitch(BIG,&HydEng3,BOTH,0,1),		// Chip 0 pin 10
	PSXSwitch(ROTARY,&HydDem3,ON,1),		// Chip 0 pin 11
	PSXSwitch(ROTARY,&HydDem3,ON,2),		// Chip 0 pin 12
	PSXSwitch(ROTARY,&HydDem3,ON,3),		// Chip 0 pin 13
	PSXSwitch(ROTARY,&HydDem4,ON,0),		// Chip 0 pin 14
	PSXSwitch(BIG,&HydEng4,BOTH,0,1),		// Chip 0 pin 15
	PSXSwitch(ROTARY,&HydDem4,ON,1),		// Chip 0 pin 16

};

//  OUTPUTS - Lights etc
// ---------------------------------------------------------------------------------------------------------

SET_OUTPUT_DEFAULTS();

PSXOutput Outputs[] = {                                          			// Create array of outputs - index=pin
	PSXOutput(BACKLIGHT,gDivAislePnlT144),    			 				// Foundation Pin 1 (0)- 5V Backlighting
	PSXOutput(GENERAL_OUT, gDivAislePnlT144),							// Foundation Pin 2 (1)- Redet Line To FSP Digital Board
	PSXOutput(BLANKOUT),   											// Foundation Pin 3 (2)-
	PSXOutput(BLANKOUT),   											// Foundation Pin 4 (3)-
	PSXOutput(GENERAL_OUT, gDivAislePnlT144),    			 			// Foundation Pin 5 (4)- Printer Power Relay
	PSXOutput(BLANKOUT),							   				// Foundation Pin 6 (5)-
	PSXOutput(BLANKOUT),   											// Foundation Pin 4 (6)
	PSXOutput(GENERAL_OUT, gDivAislePnlT144) 							// Foundation Pin 4 (7)- Relay for Circulation Fans

};

//Requires dictionary entries;
/*
	#ARINC
	Qa223	ARINC_SYS_TO_PRINTER1	Qa223	ARINC	1	1		ARINC word from SYS (Switch) to Printer
	Qa1223	ARINC_FROM_PRINTER1		Qa1223	ARINC	1	1		ARINC word from DID to Switch	C;ARINC740;;300;223;;
 */

// ARINC Setup / defintions
// ---------------------------------------------------------------------------------------------------------
SimARINCBus myBus=SimARINCBus(17,LOWSPEED);

// ARINC 740 SYS IDs
// ---------------------------------------------------------------------------------------------------------
#define FMC1 		LBL300
#define FMC2 		LBL301
#define AIDS 		LBL302
#define CFDUI		LBL303
#define ACARS 		LBL304
#define WBS 		LBL305
#define SATCOM		LBL307

// ARINC 740 DEV IDs
// ---------------------------------------------------------------------------------------------------------
#define PRINTER_1 	LBL223
#define PRINTER_2 	LBL224

// SYS ID Word  Label
// ---------------------------------------------------------------------------------------------------------
#define DIDQUERY 	LBL172

// PRINTER Commands
// ---------------------------------------------------------------------------------------------------------
#define ENQ 		0b0000101
#define ACK 		0b0000110
#define NAK 		0b0010110
#define DC2 		0b0010010
#define DC3 		0b0010011
#define STX 		0b0000010
#define CTL		0b0000001
#define EOT 		0b0000100
#define ETX 		0b0000011

// Set Printer number and System. Should match keying on device.
unsigned long thisDID=PRINTER_1;										// attached deviceID
unsigned long thisSYS=FMC1;											// SYStem being mimicked

uint8_t thisPAL=0;													// received printer ID (PID) - also DID but for tracking if received or not
unsigned long SYSIdentifierWord=0UL;

unsigned long oldStatus=0L;											// track 350 printer status
unsigned long oldErrCode=99L;											// track 350 printer error codes

SSTimer SYSIDTimer=SSTimer(1000);

//ARINC DEBUG
//-----------------------------------------

//==========================================================================================================
//  SETUP - Runs once - intialises all items
//==========================================================================================================
void setup() {
	SETUP_INIT();                                                            	// Essential - stop watchdog, begin SPI
	SETUP_NOTIFY();
	SETUP_SWITCH_INPUTS();                                                   	// Setup Digital Switches and Arrays
	SETUP_DIGITAL_OUTPUTS();                                                 	// Setup Digital Outputs and Arrays
	//Serial.begin(115200);
	SETUP_ARINC_BUS(myBus);
	SETUP_NETWORKING();                                                      	// Start PSX Ethernet client

	RESET_SIMARINC_BOARD();											// Reboot the daughterboard - wait to come up
     delay(3000);

     SETUP_WATCHDOG();                                                        	// Enable watchdog timer to catch '
     setupARINC();													// do instantiation prior to loop for speicif cconfigurations

 	//MANUAL_SET_OUTPUT(4,4095);
}

//==========================================================================================================
//  MAIN LOOP - Loops continuously
//==========================================================================================================
void loop(){
	if (dataAvailable){                                                      	// Flag - We have  Ethernet data - lets process!

		CHECK_SYSTEM_COMMANDS {                                               // Check for system commands and process (e.g. load1,2,3, id etc)
			UPDATE_SYSTEM();                                                 // Action any commands
			if(loadComplete){
				client.println("notify=Qa223");						// Printer 1 is DID 223 so ARINC word 223 (could be somethign else but 223 it is)
		 	}
		 	CHECK_SIT_LOAD();                                   			// If situation load just completed, initialise switch states (and send)

		}

		CHECK_QS {    		                                           		// if a Qs received, process
			CHECK_LIGHT_VOLTAGES {UPDATE_LIGHTS();}
			CHECK_DIMTEST_VOLTAGES {UPDATE_DIMTEST();}
		}

		CHECK_QI {                                                            // if a Qi received, process
		 	if(qIndex==PrinterStat)  {
		 		checkPrintPower();
		 	}
		 	else if(qIndex==AirconSources){							// check the Power bits to power the clock displays
    				if(((atoi(qChars)&16)==16)||(atoi(qChars)&32)==32){							// if bit set, trim powered
    				MANUAL_SET_OUTPUT(7,4095);
				} else {
    				MANUAL_SET_OUTPUT(7,0);
				}
    			}

		}

		CHECK_QH {                                                           	// if a Qh received, process
			CHECK_DIMTEST_SWITCH {UPDATE_DIMTEST_SWITCH();}                  // If Indicator Dim / Test changes, action - must be first in check
		}

		CHECK_QA {

			unsigned long outval=atol(qChars);							// get ARINC word into a long
			#ifdef DEBUG
			outputARINCDebug("S",1,outval);
			#endif
			if(qIndex==ARINC_SYS_TO_PRINTER1){							// defined in Dictionary - if incoming ARINC data addressed to this printer
				myBus.sendData(outval,B0001);							// send to Printer on bus B0001, first bus.
				SYSIDTimer.reset();
			}
		}

		CHECK_ADDON_COMMANDS();                                            	// Process any "addon=" commands - do after Q codes for speed.
		CLEANUP_NETWORK_DATA();                                              	// Resets Ethernet, cleaning up any recieved data
	}

	// Send SID regularly - REQUIRED to keep printer alive
	if(SYSIDTimer.expired()){
		myBus.sendData(SYSIdentifierWord,B0001);						// Send to first Bus Binary 00000001
		SYSIDTimer.reset();
	}

	if(!blockingFlag){
		if(myBus.RxAvailable()){
			unsigned long data=myBus.getData();
	  		byte frombus=myBus.getBusNumber();						// Get bus number, will be 1 to 4.
			#ifdef DEBUG
			outputARINCDebug("D",frombus,data);
			#endif

	   		//if(frombus==1){										// our printer bus (buss are 1 to 4)
				byte wrd=data&0xFF;

	   			if( wrd==LBL350){								// if STATUS Word
	   				byte stat(data>>15&0x01);
	   				uint8_t errcode= (data>>10)&0x07;

   					if(errcode!=oldErrCode){
   						oldErrCode=errcode;
    						#ifdef DEBUG
   						Serial.print("ERROR STATUS: ");
   						Serial.println(errcode,BIN);
   						#endif
   					}
	   			}

	   			//now send raw word upstream to switch
	   			client.print("Qa");
	   			client.print(ARINC_FROM_PRINTER1);
	   			client.print("=");
	   			client.println(data,BIN);
	   		//}
		}
	}

	CHECK_DIGITAL_INPUTS();                                                	// Checks for interrupts on switches and encoders and action
	UPDATE_DIGITAL_OUTPUTS();                                              	// if outputs (Lights etc) require updating, sends update
	CHECK_FOR_NETWORK_DATA();      			                     		// GET NEXT ETHERNET STREAM
	RESET_WATCHDOG();
}

/**
 * Printer power is derived from Qi115="PrinterStat"; Mode=ECON; Min=0; Max=7;
	Code: Qi115
	Name: PrinterStat
	Mode: ECON
	Range: 0 .. 7
  Add-ons can: Read only

  Description:
	This is a bitmask indicating the status of the flight deck printer:
	bit 1 : Powered
	bit 2 : Feeding
	bit 4 : Busy

 *
 */
void checkPrintPower(){

	int val=atoi(qChars);

	if(val&0x01==1){					// if the 'powered' but is set
		MANUAL_SET_OUTPUT(4,PWM_ON);
	} else {
		MANUAL_SET_OUTPUT(4,PWM_OFF);
	}

}

/**
 *
 * Setup SID word to retransmit to printer
 *
 * Configure Duaghterboard to single data only and Send command byte
 */
void setupARINC(){

	SYSIdentifierWord|= LBL172;				// Octal label 172. Need to add SYSID as well
	SYSIdentifierWord|= (thisSYS<<8);			// update sys identifier to include the specific system

	byte cmdbyte=0b00110000;					// command byte applies to bus 0 and 1 (first and second bus)
	cmdbyte|=INHIBIT_RE_TX;					// set low bits to inhibit auto-retransmit as ARINC740 ( and turns off ONCHANGE only)
	Serial.print("CMD Byte sent: ");
	Serial.println(cmdbyte,BIN);
	myBus.sendCommandByte(cmdbyte);
}

/**
 * Debug output for ARINC data to see what is happening
 */
void outputARINCDebug(String caller, byte outbus,long theword){

	char outlbl[10];
	ARINCWord myWord=ARINCWord();
	myWord.setWord(theword);
	sprintf(outlbl, " %01d  | %03d   |  ",outbus,myWord.getRawLabel());
     #ifdef DEBUG
	/*
	Serial.print(caller);		// Sys or Device
	Serial.print(" | ");

	Serial.print(outlbl);
	padZeros(theword);
	Serial.println(theword,BIN);
     */
     client.print(caller);		// Sys or Device
	client.print(" | ");

	client.print(outlbl);
	padZeros(theword);
	client.println(theword,BIN);

     #endif
}

/*
 * Not elegant, but does the job
 * Print leading zeros for binary long
 *
 */
void padZeros(unsigned long inNum){
	int i=31;
	while((inNum>>i)==0){
	     client.print(B0);
		i=i-1;
	}
}

void getControlWord(){

	byte cmdbyte=0b00010000;					// command byte applies to bus 0 (first bus)

	cmdbyte|=0x09;							// read reg

	uint16_t wrd= myBus.getControlWord();
	client.println(wrd,BIN);

}
```

---

## SimBridge
*From: SimBridge.h*

Four-channel TLC5940 H-bridge driver (up to 3 A per motor).

### Methods

- `void update(bool dir, uint16_t speed)` — Set direction (0/1) and speed (0–4095); speed 0 calls brake()
- `void brake()` — Active stop: ground channels 4095, supply channels 0; sets updateLightFlag
- `uint16_t getSpeed()` — Return last speed passed to update() (0–4095)
- `bool getDir()` — Return last direction passed to update() (0 or 1)

### Example sketch: motor_drive.ino

```cpp
#include <Tlc5940.h>
#include <SimMotor.h>

Tlc5940 Tlc;                       ///< TLC5940 instance (normally from PSXCommon).
volatile bool updateLightFlag = false; ///< TLC update flag (normally from PSXCommon).

/** LV405 motor on TLC channels 0 (dir1 input) and 1 (dir0 input). */
SimMotor motor(0, 1);

void setup()
{
    Serial.begin(9600);
    Tlc.init();
}

void loop()
{
    Serial.println("Direction 1 half-speed");
    motor.update(1, 2048);
    Tlc.update();
    delay(1000);

    Serial.println("Direction 0 half-speed");
    motor.update(0, 2048);
    Tlc.update();
    delay(1000);

    Serial.println("Brake");
    motor.brake();
    Tlc.update();
    delay(500);
}
```

---

## SimDhcp
*From: SimDhcp.h*

One-shot blocking DHCP client (transient socket).

### Public Variables

- `uint8_t sock`

### Example sketch: Dhcp_Acquire.ino

```cpp
#include <Ethernet.h>
#include <SimDhcp.h>

byte mac[] = { 0xDE, 0xAD, 0xBE, 0xEF, 0xFE, 0xED };

SimDhcp dhcp;

static void printIp(const char *label, const uint8_t a[4]) {
  Serial.print(label);
  Serial.print(a[0]); Serial.print('.'); Serial.print(a[1]); Serial.print('.');
  Serial.print(a[2]); Serial.print('.'); Serial.println(a[3]);
}

void setup() {
  Serial.begin(115200);
  delay(100);

  uint8_t ip[4], gw[4], sub[4];
  if (dhcp.acquire(mac, ip, gw, sub, 8000)) {
    Serial.println("DHCP lease obtained:");
    printIp("  IP:     ", ip);
    printIp("  Gateway:", gw);
    printIp("  Subnet: ", sub);
  } else {
    Serial.println("DHCP failed - using static 192.168.1.240");
    Ethernet.begin(mac, IPAddress(192, 168, 1, 240));
  }
}

void loop() {
}
```

---

## SimExpAdc
*From: SimExpAdc.h*

MCP3008/MCP3208 reader that asserts its chip-select through an MCP23S17 output bit.

### Methods

- `void init()` — Configure the expander port and park the chip-select high.
  - Note: Call from `setup()` after `SimStepEngine::begin().` If the chip-select shares its expander with SimStepper's DIR/ENA port, the chip-select is routed through the engine's cached byte instead of a private one — see the module page. Sets port B to outputs with interrupt-on-change and pull-ups disabled, leaving port A alone as an interrupt-driven input port.
- `uint16_t read(uint8_t channel)` — Read one channel at the ADC's native resolution.
  - `channel`: Channel 0-7.
  - Returns: 0-1023 for an MCP3008, 0-4095 for an MCP3208; `0` if unconfigured or the channel is out of range.
  - Note: Single-ended mode. Masks interrupts only for the three-byte transfer itself, which is the same ~8 us window the stock MCP drivers use.
  - Note: Must not be called from an interrupt handler — it uses the shared SPI bus, which the Ethernet driver accesses unguarded from the main loop.
- `uint16_t readScaled(uint8_t channel)` — Read one channel normalised to 10 bits.
  - `channel`: Channel 0-7.
  - Returns: 0-1023 regardless of which ADC is fitted.
  - Note: Lets a sketch feed `PSXAnalog,` whose scaling assumes a 10-bit input, without caring which device is on the board. An MCP3208 reading is shifted right by 2.
- `void setSpare(uint8_t bit, bool on)` — Drive a spare bit on the same expander output port.
  - `bit`: Bit position 0-7.
  - `on`: Output level.
  - Note: Takes effect immediately. The seven bits not used by the chip-select default high at `init().`

### Example sketch: trim_2axis_mcp3008.ino

```cpp
#include <Arduino.h>
#include <config.h>
//==========================================================================================================

// SimStack / Panel Info
// --------------------------
SIMSTACK_CODE(TA2);                                                 // 3 characters, unique on the network
SIMSTACK_DESCRIPTION(Cyclic Trim ADC);                              // shown in the Router

SIMSTACK_IP(192,168,25,153);                                        // IP address of this SimStack
SERVER_IP(192,168,25,60);                                           // IP of the simulator server
SERVER_PORT(10748);                                                 // server port

SIMSTACK_ADDON_INPUT_BOARDS(1);                                     // -> NUM_MCPS = 3 (chips 0,1,2 must all be fitted)
SIMSTACK_ADDON_OUTPUT_BOARDS(0);                                    // no TLC5940 — this is what frees Timer1/Timer2

#define ANALOG                                                      // brings in checkLimits() / analogSendTime()
#define HARD_RESET_D6                                               // REQUIRED: without a HARD_RESET_* the reset path
                                                                    // references Tlc.set(), which links Tlc5940.o and
                                                                    // takes Timer1 and Timer2 back off the step engine.
// Deliberately NOT defined: LIGHTS, OUTPUTS (would pull in the TLC5940), SWITCHES (no buttons on this board).

 /********************************************************************************************************
 *  CORE SYSTEM INCLUDES - DO NOT EDIT!                                                                  *
 *********************************************************************************************************/
 #include <SPI.h>
 #include <Ethernet.h>
 #include <EthernetClient.h>
 #include <EEPROM.h>
 #include <utility/w5100.h>
 #include <PSXCommon.h>
 #include <PSXPower.h>
 #include <PSXMCP23S17.h>
 #include <PSXSwitch.h>
 #include <PSXAnalog.h>
 #include <PSXArray.h>
 #include <PSXInput.h>
 #include <SimStepper.h>
 #include <SimExpAdc.h>
 /*******************************************************************************************************/

QS_VAR_ARRAY {};
QI_VAR_ARRAY {};
QH_VAR_ARRAY {};

//==========================================================================================================
// HARDWARE MAP
//==========================================================================================================

const byte TRIM_CHIP  = 1;                                          // trim switches on its port A, DIR/ENA on its port B
const byte LIMIT_CHIP = 2;                                          // limit switches on its port A

// Trim switch bits — chip 1 port A, which appears in bits 0-7 of Chip[1].port()
const byte SW_PITCH_UP = 0;
const byte SW_PITCH_DN = 1;
const byte SW_ROLL_R   = 2;
const byte SW_ROLL_L   = 3;

// Limit switch bits — chip 2 port A, bits 0-7 of Chip[2].port()
const byte LIM_PITCH_NEG = 0;
const byte LIM_PITCH_POS = 1;
const byte LIM_ROLL_NEG  = 2;
const byte LIM_ROLL_POS  = 3;

// Travel in steps from centre to each mechanical stop — used to re-datum on a limit contact
const int32_t TRAVEL_STEPS = 12000;

// MCP3008 channels
const byte ADC_PITCH = 0;
const byte ADC_ROLL  = 1;

// Q codes reported to the simulator (Qh<code>=<0..1023>)
uint16_t QhCyclicPitch = 500;
uint16_t QhCyclicRoll  = 501;

//==========================================================================================================
// OBJECTS
//==========================================================================================================

//                    STEP  DIR  ENA
SimStepper TrimPitch( A0,    0,   4 );
SimStepper TrimRoll ( A1,    1,   5 );

SimExpAdc  Adc(&Chip[TRIM_CHIP], 7, SIMEXPADC_MCP3008);             // CS shares the DIR/ENA port — see SimExpAdc docs

// The second argument is an MCP3008 CHANNEL, not an Arduino analog pin — these objects are fed by
// reportAxis() below, which never calls analogRead().
PSXAnalog  CyclicPitch(RAW, ADC_PITCH, &QhCyclicPitch);
PSXAnalog  CyclicRoll (RAW, ADC_ROLL,  &QhCyclicRoll);

uint16_t trimBits  = 0xFFFF;                                        // last level read of the trim chip (idle = all high)
uint16_t limitBits = 0xFFFF;
uint32_t lastSample = 0;

const uint16_t SAMPLE_MS = 5;                                       // switch/limit polling cadence

//==========================================================================================================
// HELPERS
//==========================================================================================================

// Latch or clear an axis's end-of-travel state from its two limit switches (active low).
// On contact the step counter is re-datumed: the hardware cut-out disables the driver while the
// engine keeps counting pulses, so without this the reported position would drift every time.
void serviceLimit(SimStepper &axis, uint16_t bits, byte negBit, byte posBit)
{
    if ((bits & ((uint16_t)1 << negBit)) == 0) {
        axis.onLimit(-1);
        axis.setPosition(-TRAVEL_STEPS);
    } else if ((bits & ((uint16_t)1 << posBit)) == 0) {
        axis.onLimit(1);
        axis.setPosition(TRAVEL_STEPS);
    } else {
        axis.onLimit(0);
    }
}

// Report one analog axis, mirroring readAnalog() in PSXCommon.h but sourcing the value from the
// external ADC instead of the onboard one. The throttle and dead-band helpers are reused as-is.
void reportAxis(PSXAnalog &input, byte channel)
{
    if (!analogSendTime(&input)) {
        return;
    }
    uint16_t value = checkLimits(Adc.readScaled(channel));
    if (abs(((int)input.getQvalue()) - ((int)value)) > analog_AntiJitter) {
        const char* out = input.update(value);
        if (strcmp(out, "-1") != 0) {
            client.println(out);
        }
    }
}

//==========================================================================================================
// SETUP
//==========================================================================================================
void setup()
{
    SETUP_INIT();                                                   // stop watchdog, read EEPROM, SPI.begin()

    continueSetup();                                                // instantiate the MCP23S17 chips (all 3 must be fitted)

    // Chips 1 and 2 are polled, not interrupt-driven. Disabling interrupt-on-change keeps them off
    // the shared INT line so only chip 0 can assert it — which means processInterrupts() can never
    // be handed a pin index beyond the Inputs[] array. It also makes the trim state level-based
    // rather than edge-based, which is what a hold-to-run control needs.
    Chip[TRIM_CHIP].writeByte(PSXMCP23S17::GPINTENA, 0x00);
    Chip[LIMIT_CHIP].writeByte(PSXMCP23S17::GPINTENA, 0x00);

    SimStepEngine::begin(&Chip[TRIM_CHIP]);                         // Timer2 + the DIR/ENA output port

    // Initialise the ADC immediately after begin(), BEFORE the axes. begin() drives the whole
    // output port low, which momentarily asserts the ADC's chip-select because it shares this
    // port; Adc.init() releases it. Doing this first keeps that window down to nothing.
    Adc.init();

    TrimPitch.init();
    TrimPitch.setRunRate(1200);                                     // steps/s once up to speed
    TrimPitch.setRamp(9000);                                        // steps/s/s — a loaded jackscrew will stall without this
    TrimPitch.setArmDelay(10);                                      // ms for DIR/ENA to settle before the first pulse

    TrimRoll.init();
    TrimRoll.setRunRate(1200);
    TrimRoll.setRamp(9000);
    TrimRoll.setArmDelay(10);

    analog_AntiJitter = 4;                                          // pot dead-band, in ADC counts

    SETUP_NETWORKING();                                             // start the Ethernet client
    SETUP_WATCHDOG();                                               // 8 s watchdog

    if (SimStepEngine::error()) {                                   // STEP pins on different ports, or too many axes
        client.println(F("*SIMSTEP CONFIG ERROR*"));
    }
}

//==========================================================================================================
// MAIN LOOP
//
// The trim switches are read by LEVEL on a 5 ms cadence rather than by interrupt. That is deliberate:
// GetInterruptData() returns only the first changed pin it finds, so two axes released in the same
// window would report just one — and for a hold-to-run motor control, a missed release is the one
// failure that matters. A level read is self-correcting and costs a single ~8 us SPI transaction.
//
// jog() must be called for every axis on every pass. An axis not commanded in a pass is stopped by
// the next service(), and if the loop stalls entirely the engine's deadman stops everything within
// SIMSTEP_DEADMAN_MS.
//
// The ADC is polled at the bottom of the pass, on the same main-loop thread as everything else. It
// must never move into an ISR: SimExpAdc shares the SPI bus with Ethernet and the expanders.
//==========================================================================================================
void loop()
{
    CHECK_FOR_NETWORK_DATA();

    if (dataAvailable) {
        CHECK_SYSTEM_COMMANDS {
            UPDATE_SYSTEM();
            CHECK_SIT_LOAD_BASIC();
        }
    }

    // ---- sample the trim and limit switches -------------------------------------------------
    if ((uint32_t)(millis() - lastSample) >= SAMPLE_MS) {
        lastSample = millis();
        trimBits   = Chip[TRIM_CHIP].port();
        limitBits  = Chip[LIMIT_CHIP].port();

        serviceLimit(TrimPitch, limitBits, LIM_PITCH_NEG, LIM_PITCH_POS);
        serviceLimit(TrimRoll,  limitBits, LIM_ROLL_NEG,  LIM_ROLL_POS);
    }

    // ---- command the axes -------------------------------------------------------------------
    TrimPitch.jog(simstepDirFrom(trimBits, SW_PITCH_UP, SW_PITCH_DN));
    TrimRoll .jog(simstepDirFrom(trimBits, SW_ROLL_R,   SW_ROLL_L));

    SimStepEngine::service();                                       // deadman, ramps, one batched SPI write

    // ---- poll the MCP3008 and report control position ---------------------------------------
    reportAxis(CyclicPitch, ADC_PITCH);
    reportAxis(CyclicRoll,  ADC_ROLL);

    RESET_WATCHDOG();
}
```

### Example sketch: trim_4axis_mcp3008.ino

```cpp
#include <Arduino.h>
#include <config.h>
//==========================================================================================================

// SimStack / Panel Info
// --------------------------
SIMSTACK_CODE(TA4);                                                 // 3 characters, unique on the network
SIMSTACK_DESCRIPTION(Helicopter Trim ADC);                          // shown in the Router

SIMSTACK_IP(192,168,25,154);                                        // IP address of this SimStack
SERVER_IP(192,168,25,60);                                           // IP of the simulator server
SERVER_PORT(10748);                                                 // server port

SIMSTACK_ADDON_INPUT_BOARDS(1);                                     // -> NUM_MCPS = 3 (chips 0,1,2 must all be fitted)
SIMSTACK_ADDON_OUTPUT_BOARDS(0);                                    // no TLC5940 — this is what frees Timer1/Timer2

#define ANALOG                                                      // brings in checkLimits() / analogSendTime()
#define HARD_RESET_D6                                               // REQUIRED — see the note in trim_2axis.ino
// Deliberately NOT defined: LIGHTS, OUTPUTS (would pull in the TLC5940), SWITCHES (no buttons on this board).

 /********************************************************************************************************
 *  CORE SYSTEM INCLUDES - DO NOT EDIT!                                                                  *
 *********************************************************************************************************/
 #include <SPI.h>
 #include <Ethernet.h>
 #include <EthernetClient.h>
 #include <EEPROM.h>
 #include <utility/w5100.h>
 #include <PSXCommon.h>
 #include <PSXPower.h>
 #include <PSXMCP23S17.h>
 #include <PSXSwitch.h>
 #include <PSXAnalog.h>
 #include <PSXArray.h>
 #include <PSXInput.h>
 #include <SimStepper.h>
 #include <SimExpAdc.h>
 /*******************************************************************************************************/

QS_VAR_ARRAY {};
QI_VAR_ARRAY {};
QH_VAR_ARRAY {};

//==========================================================================================================
// HARDWARE MAP
//==========================================================================================================

const byte TRIM_CHIP  = 1;                                          // trim switches on port A, DIR/ENA on port B
const byte LIMIT_CHIP = 2;                                          // limit switches on port A, ADC CS on port B

// Trim switch bits — chip 1 port A, which appears in bits 0-7 of Chip[1].port()
const byte SW_PITCH_UP  = 0;
const byte SW_PITCH_DN  = 1;
const byte SW_ROLL_R    = 2;
const byte SW_ROLL_L    = 3;
const byte SW_YAW_R     = 4;
const byte SW_YAW_L     = 5;
const byte SW_COLL_UP   = 6;
const byte SW_COLL_DN   = 7;

// Limit switch bits — chip 2 port A, bits 0-7 of Chip[2].port()
const byte LIM_PITCH_NEG = 0;
const byte LIM_PITCH_POS = 1;
const byte LIM_ROLL_NEG  = 2;
const byte LIM_ROLL_POS  = 3;
const byte LIM_YAW_NEG   = 4;
const byte LIM_YAW_POS   = 5;
const byte LIM_COLL_NEG  = 6;
const byte LIM_COLL_POS  = 7;

// Travel in steps from centre to each mechanical stop — used to re-datum on a limit contact
const int32_t TRAVEL_STEPS = 12000;

// MCP3008 channels
const byte ADC_PITCH = 0;
const byte ADC_ROLL  = 1;
const byte ADC_COLL  = 2;
const byte ADC_PEDAL = 3;

// Q codes reported to the simulator (Qh<code>=<0..1023>)
uint16_t QhCyclicPitch = 500;
uint16_t QhCyclicRoll  = 501;
uint16_t QhCollective  = 502;
uint16_t QhPedals      = 503;

//==========================================================================================================
// OBJECTS
//==========================================================================================================

//                    STEP  DIR  ENA
SimStepper TrimPitch( A0,    0,   4 );
SimStepper TrimRoll ( A1,    1,   5 );
SimStepper TrimYaw  ( A2,    2,   6 );
SimStepper TrimColl ( A3,    3,   7 );

SimExpAdc  Adc(&Chip[LIMIT_CHIP], 0, SIMEXPADC_MCP3008);            // CS on chip 2 GPB0 — chip 1 port B is full

// The second argument is an MCP3008 CHANNEL, not an Arduino analog pin — these objects are fed by
// reportAxis() below, which never calls analogRead().
PSXAnalog  CyclicPitch(RAW, ADC_PITCH, &QhCyclicPitch);
PSXAnalog  CyclicRoll (RAW, ADC_ROLL,  &QhCyclicRoll);
PSXAnalog  Collective (RAW, ADC_COLL,  &QhCollective);
PSXAnalog  Pedals     (RAW, ADC_PEDAL, &QhPedals);

uint16_t trimBits  = 0xFFFF;                                        // last level read (idle = all high, pull-ups)
uint16_t limitBits = 0xFFFF;
uint32_t lastSample = 0;

const uint16_t SAMPLE_MS = 5;                                       // switch/limit polling cadence

//==========================================================================================================
// HELPERS
//==========================================================================================================

// Latch or clear an axis's end-of-travel state from its two limit switches (active low).
// On contact the step counter is re-datumed. This matters because end-of-travel is protected by a
// hardware cut-out in the ENA chain: the driver is disabled while the engine keeps issuing pulses,
// so the counted position would otherwise drift a little on every contact.
void serviceLimit(SimStepper &axis, uint16_t bits, byte negBit, byte posBit)
{
    if ((bits & ((uint16_t)1 << negBit)) == 0) {
        axis.onLimit(-1);
        axis.setPosition(-TRAVEL_STEPS);
    } else if ((bits & ((uint16_t)1 << posBit)) == 0) {
        axis.onLimit(1);
        axis.setPosition(TRAVEL_STEPS);
    } else {
        axis.onLimit(0);
    }
}

// Report one analog axis, mirroring readAnalog() in PSXCommon.h but sourcing the value from the
// external ADC instead of the onboard one. The throttle and dead-band helpers are reused as-is.
void reportAxis(PSXAnalog &input, byte channel)
{
    if (!analogSendTime(&input)) {
        return;
    }
    uint16_t value = checkLimits(Adc.readScaled(channel));
    if (abs(((int)input.getQvalue()) - ((int)value)) > analog_AntiJitter) {
        const char* out = input.update(value);
        if (strcmp(out, "-1") != 0) {
            client.println(out);
        }
    }
}

//==========================================================================================================
// SETUP
//==========================================================================================================
void setup()
{
    SETUP_INIT();                                                   // stop watchdog, read EEPROM, SPI.begin()

    continueSetup();                                                // instantiate the MCP23S17 chips (all 3 must be fitted)

    // Chips 1 and 2 are polled, not interrupt-driven — see the note above loop().
    Chip[TRIM_CHIP].writeByte(PSXMCP23S17::GPINTENA, 0x00);
    Chip[LIMIT_CHIP].writeByte(PSXMCP23S17::GPINTENA, 0x00);

    SimStepEngine::begin(&Chip[TRIM_CHIP]);                         // Timer2 + the DIR/ENA output port

    TrimPitch.init();  TrimPitch.setRunRate(1200);  TrimPitch.setRamp(9000);
    TrimRoll .init();  TrimRoll .setRunRate(1200);  TrimRoll .setRamp(9000);
    TrimYaw  .init();  TrimYaw  .setRunRate(900);   TrimYaw  .setRamp(7000);
    TrimColl .init();  TrimColl .setRunRate(900);   TrimColl .setRamp(7000);

    TrimColl.setInvertDir(true);                                    // collective jackscrew is handed the other way

    // The chip-select is on chip 2, which the step engine never touches, so unlike the two-axis
    // board there is no shared output port and the ordering against the axis init() calls is free.
    Adc.init();

    analog_AntiJitter = 4;                                          // pot dead-band, in ADC counts

    SETUP_NETWORKING();                                             // start the Ethernet client
    SETUP_WATCHDOG();                                               // 8 s watchdog

    if (SimStepEngine::error()) {                                   // STEP pins on different ports, or too many axes
        client.println(F("*SIMSTEP CONFIG ERROR*"));
    }
}

//==========================================================================================================
// MAIN LOOP
//
// The trim switches are read by LEVEL on a 5 ms cadence rather than by interrupt. GetInterruptData()
// returns only the first changed pin it finds, so two axes released in the same window would report
// just one — and for a hold-to-run motor control a missed release is the one failure that matters.
// A level read is self-correcting and costs a single ~8 us SPI transaction.
//
// jog() must be called for every axis on every pass. An axis not commanded in a pass is stopped by
// the next service(); if the loop stalls entirely (the classic case is ethernetConnect() spinning on
// a dropped link) the engine's deadman stops everything within SIMSTEP_DEADMAN_MS.
//
// The ADC is polled at the bottom of the pass, on the same main-loop thread as everything else. It
// must never move into an ISR: SimExpAdc shares the SPI bus with Ethernet and the expanders.
//==========================================================================================================
void loop()
{
    CHECK_FOR_NETWORK_DATA();

    if (dataAvailable) {
        CHECK_SYSTEM_COMMANDS {
            UPDATE_SYSTEM();
            CHECK_SIT_LOAD_BASIC();
        }
    }

    // ---- sample the trim and limit switches -------------------------------------------------
    if ((uint32_t)(millis() - lastSample) >= SAMPLE_MS) {
        lastSample = millis();
        trimBits   = Chip[TRIM_CHIP].port();
        limitBits  = Chip[LIMIT_CHIP].port();

        serviceLimit(TrimPitch, limitBits, LIM_PITCH_NEG, LIM_PITCH_POS);
        serviceLimit(TrimRoll,  limitBits, LIM_ROLL_NEG,  LIM_ROLL_POS);
        serviceLimit(TrimYaw,   limitBits, LIM_YAW_NEG,   LIM_YAW_POS);
        serviceLimit(TrimColl,  limitBits, LIM_COLL_NEG,  LIM_COLL_POS);
    }

    // ---- command the axes -------------------------------------------------------------------
    TrimPitch.jog(simstepDirFrom(trimBits, SW_PITCH_UP, SW_PITCH_DN));
    TrimRoll .jog(simstepDirFrom(trimBits, SW_ROLL_R,   SW_ROLL_L));
    TrimYaw  .jog(simstepDirFrom(trimBits, SW_YAW_R,    SW_YAW_L));
    TrimColl .jog(simstepDirFrom(trimBits, SW_COLL_UP,  SW_COLL_DN));

    SimStepEngine::service();                                       // deadman, ramps, one batched SPI write

    // ---- poll the MCP3008 and report control position ---------------------------------------
    reportAxis(CyclicPitch, ADC_PITCH);
    reportAxis(CyclicRoll,  ADC_ROLL);
    reportAxis(Collective,  ADC_COLL);
    reportAxis(Pedals,      ADC_PEDAL);

    RESET_WATCHDOG();
}
```

---

## SimMdns
*From: SimMdns.h*

mDNS responder advertising one configurable `<host>.local` A-record.

### Methods

- `bool begin(const char *host, const uint8_t ip[4], uint8_t sock = 3)` — Open the multicast socket and announce `host` -> `ip.`
  - `host`: Single DNS label (e.g. "ftr" => answers "ftr.local"); clamped to SIMMDNS_MAX_LABEL.
  - `ip`: The board's current IPv4 address to advertise (4 bytes).
  - `sock`: W5500 socket to hold for mDNS (default 3).
  - Returns: true if the multicast socket opened (UDP state reached).
  - Note: Programs the group destination registers before opening and passes SnMR::MULTI as the socket() flag (see SimUdp::beginMulticast).
- `void setIp(const uint8_t ip[4])` — Update the advertised A-record IP (e.g. after a lease change).
- `void service()` — Answer inbound queries naming us and re-announce ~every 5 s. Call from loop().

### Example sketch: Mdns_Responder.ino

```cpp
#include <Ethernet.h>
#include <SimMdns.h>

byte mac[] = { 0xDE, 0xAD, 0xBE, 0xEF, 0xFE, 0xED };
byte ip[]  = { 192, 168, 1, 240 };

SimMdns mdns;

void setup() {
  Serial.begin(115200);
  delay(100);
  Ethernet.begin(mac, IPAddress(ip[0], ip[1], ip[2], ip[3]));
  if (mdns.begin("simnet", ip)) Serial.println("mDNS up: simnet.local");
  else                          Serial.println("mdns.begin() failed");
}

void loop() {
  mdns.service();    // answer queries + periodic re-announce
}
```

---

## SimMotor
*From: SimMotor.h*

Low-current motor control via TLC5940 PWM channels for SimStack.

### Methods

- `void update(bool dir, uint16_t speed)` — Set direction (0/1) and speed (0–4095); speed 0 calls brake()
- `void brake()` — Active stop: set both supply channels to 0; sets updateLightFlag
- `uint16_t getSpeed()` — Return last speed passed to update() (0–4095)
- `bool getDir()` — Return last direction passed to update() (0 or 1)

### Example sketch: motor_drive.ino

```cpp
#include <Tlc5940.h>
#include <SimMotor.h>

Tlc5940 Tlc;                       ///< TLC5940 instance (normally from PSXCommon).
volatile bool updateLightFlag = false; ///< TLC update flag (normally from PSXCommon).

/** LV405 motor on TLC channels 0 (dir1 input) and 1 (dir0 input). */
SimMotor motor(0, 1);

void setup()
{
    Serial.begin(9600);
    Tlc.init();
}

void loop()
{
    Serial.println("Direction 1 half-speed");
    motor.update(1, 2048);
    Tlc.update();
    delay(1000);

    Serial.println("Direction 0 half-speed");
    motor.update(0, 2048);
    Tlc.update();
    delay(1000);

    Serial.println("Brake");
    motor.brake();
    Tlc.update();
    delay(500);
}
```

---

## SimOLED
*From: SimOLED.h*

SSD1306 128×32 I2C OLED display driver for SimStack.

### Methods

- `void begin(uint8_t height = 32)` — Send the SSD1306 initialisation sequence and clear the display. Call once in setup().
  - `height`: Panel height in pixels: 32 (default, 128x32) or 64 (128x64). Selects the multiplex ratio and COM-pin configuration and sets the active page count.
- `void setClock(uint32_t clock)` — Set the I2C bus clock frequency.
  - `clock`: Frequency in Hz (e.g. 400000 for Fast Mode, 1000000 for Fast-Mode Plus).
- `void clear()` — Clear the entire display (all pages) and reset the cursor to (0, 0).
- `void clearPage(uint8_t page)` — Clear a single page (8-pixel-high row) without moving the cursor.
  - `page`: Page index (0–3 for a 32-pixel-high display).
- `void setFont(const SimOLED_Font_t* font)` — Set the active font for subsequent print operations.
  - `font`: Pointer to a `SimOLED_Font_t` descriptor in PROGMEM.
- `void setScale(uint8_t scale)` — Set the integer scale factor applied to all rendered text.
  - `scale`: 1 = normal size, 2 = double, 3 = triple (clamped to 1–3).
- `void setCursor(uint8_t x, uint8_t y)` — Set the text cursor to a pixel position.
  - `x`: Column in pixels (0–127).
  - `y`: Row in pixels (0–31).
- `void print(const char* str)` — Print a null-terminated string from RAM starting at the current cursor.
  - `str`: Pointer to the string in RAM.
- `void print(const __FlashStringHelper* str)` — Print a Flash string (from the `F()` macro) at the current cursor.
  - `str`: Flash string pointer; read via `pgm_read_byte()` on AVR.
- `void printChar(char ch)` — Print a single character at the current cursor and advance it.
  - `ch`: ASCII character to render.
- `void printAt(uint8_t x, uint8_t y, const char* str)` — Move cursor to (x, y) then print a RAM string.
  - `x`: Column in pixels (0–127).
  - `y`: Row in pixels (0–31).
  - `str`: Pointer to the string in RAM.
- `void printAt(uint8_t x, uint8_t y, const __FlashStringHelper* str)` — Move cursor to (x, y) then print a Flash string.
  - `x`: Column in pixels (0–127).
  - `y`: Row in pixels (0–31).
  - `str`: Flash string pointer; read via `pgm_read_byte()` on AVR.
- `void printInt(int16_t value)` — Print a signed 16-bit integer as decimal text.
  - `value`: Integer to render.
- `void setContrast(uint8_t value)` — Set the display contrast and adjust pre-charge/VCOMH for perceived linearity.
  - `value`: Contrast level (0 = dimmest, 255 = brightest).
- `void invertDisplay(bool invert)` — Toggle the display between normal and inverted colour.
  - `invert`: `true` = inverted (black on white), `false` = normal.
- `void setFlip(bool flipHorizontal, bool flipVertical)` — Mirror the displayed image horizontally and/or vertically.
  - `flipHorizontal`: `true` = segment re-map 0xA0 (default 0xA1).
  - `flipVertical`: `true` = COM output scan direction 0xC0 (default 0xC8). Both `true` is a 180&deg; rotation — the setting for a panel mounted upside-down. The mapping is a point reflection, so nothing in the sketch changes: text drawn at (0, 8) still reads from the top-left of the physically rotated panel.
  - Note: The vertical half (COM scan) takes effect immediately on what is already displayed; the horizontal half (segment re-map) affects only data written @e after the command (SSD1306 datasheet §10.1.10). Call this directly after `begin(),` or follow it with `clear()` and a full repaint.
- `void on()` — Wake the display from sleep mode (SSD1306 command 0xAF).
- `void off()` — Put the display into sleep mode (SSD1306 command 0xAE).

### Example sketch: SimOLED_HelloWorld.ino

```cpp
#include <Wire.h>
#include <SimOLED.h>
#include <SimOLED_fonts/SimOLED_Font5x7.h>

SimOLED oled(0x3C);

void setup() {
    Wire.begin();
    oled.begin();
    oled.setFont(&SimOLED_Font5x7);

    oled.clear();
    oled.setCursor(0, 0);
    oled.print(F("Hello SimStack!"));

    oled.setCursor(0, 12);
    oled.print(F("OLED 128x32"));

    // Show scaled text on bottom area
    oled.setScale(2);
    oled.setCursor(0, 20);
    oled.print(F("BIG"));
}

void loop() {
    // Nothing to update in this example
}
```

### Example sketch: SimOLED_MultiFont.ino

```cpp
#include <Wire.h>
#include <SimOLED.h>
#include <SimOLED_fonts/SimOLED_Font5x7.h>
#include <SimOLED_fonts/SimOLED_Font8x16.h>
#include <SimOLED_fonts/SimOLED_Font3x5.h>

SimOLED oled(0x3C);

void setup() {
    Wire.begin();
    oled.begin();

    oled.clear();

    // Large heading
    oled.setFont(&SimOLED_Font8x16);
    oled.printAt(0, 0, F("HDG 270"));

    // Small status line at bottom
    oled.setFont(&SimOLED_Font3x5);
    oled.printAt(0, 20, F("ALT:"));

    // Medium value next to label
    oled.setFont(&SimOLED_Font5x7);
    oled.setCursor(20, 18);
    oled.printInt(35000);
    oled.print(F("FT"));

    // Compact info on last line
    oled.setFont(&SimOLED_Font3x5);
    oled.printAt(0, 27, F("SPD:250 VS:-1200"));
}

void loop() {
    // In a real SimStack sketch, you would update values here
    // when dataAvailable is set by readPSXEthernet()
}
```

---

## SimStepper
*From: SimStepper.h*

One TB6600-class stepper axis: native STEP pin, DIR and ENA on an MCP23S17 output port.

### Methods

- `void init()` — Claim an engine slot, configure the STEP pin and park DIR/ENA.
  - Note: Call once from `setup(),` after `SimStepEngine::begin().` Sets
- `void setRunRate(uint16_t stepsPerSec)` — Set the steady jog rate.
  - `stepsPerSec`: Target rate; clamped to `SIMSTEP_MAX_RATE.`
- `void setRamp(uint16_t stepsPerSec2)` — Set the acceleration used to reach `setRunRate().`
  - `stepsPerSec2`: Acceleration in steps/s/s; `0` means step straight to full rate.
  - Note: A loaded jackscrew will stall if started at full rate from rest, so this is a functional setting rather than a cosmetic one. Deceleration is not ramped — see the "Stopping is immediate" note on the module page.
- `void setArmDelay(uint16_t ms)` — Set the settling time between writing DIR/ENA and the first STEP edge.
  - `ms`: Delay in milliseconds; default 10.
  - Note: Covers the TB6600 optocoupler settling time. The wait is non-blocking, and at 10 ms it is imperceptible to a pilot pressing a switch.
- `void setInvertDir(bool invert)` — Reverse the sense of the DIR output.
  - `invert`: `true` to swap which way `jog(+1)` drives the mechanism.
  - Note: Lets a back-to-front actuator be corrected in firmware instead of by rewiring.
- `void setIdleHold(bool hold)` — Choose whether ENA stays asserted when the axis is idle.
  - `hold`: `true` (default) keeps the driver energised so it holds position.
  - Note: Dropping ENA between trims lets a non-self-locking jackscrew back-drive under spring load, walking the datum. Only disable holding torque once that has been checked on the actual mechanism.
- `void jog(int8_t dir)` — Command the axis for this main-loop pass.
  - `dir`: `+1` forward, `-1` reverse, `0` stop.
  - Note: **Must be called every pass**, whether or not the direction changed — it is what tells the engine the axis is still wanted. An axis not commanded in a pass is stopped by the next `SimStepEngine::service().` A change of direction is handled as a stop followed by a fresh arm, so the driver always sees DIR settle before the next pulse.
- `void stop()` — Stop immediately.
  - Note: Clears the axis's active bit, so pulses cease on the next tick with no SPI transaction involved. ENA is then released or held per `setIdleHold().`
- `void enable(bool on)` — Drive the ENA output directly.
  - `on`: `true` to energise the driver, `false` to release it.
  - Note: Intended for fault handling, e-stop and power-up. Normal arming is automatic.
- `void onLimit(int8_t which)` — Report that an end-of-travel limit has been reached.
  - `which`: `+1` for the positive-direction limit, `-1` for the negative,
  - Note: Stops the axis and refuses further motion *into* that limit; motion away from it clears the latch automatically. Pair with `setPosition()` to re-datum the step counter to the known end position, which recovers the accuracy lost while the hardware cut-out held the driver disabled and the engine kept counting.
- `int32_t position()` — Read the accumulated step position.
  - Returns: Signed step count since the last `zero()` or `setPosition().`
  - Note: Read atomically. This is an estimate: any steps lost to a stall, or issued while a hardware cut-out held the driver off, are not observable in firmware.
- `void zero()` — Reset the step counter to zero.
- `void setPosition(int32_t steps)` — Force the step counter to a known value.
  - `steps`: New step count.
  - Note: Use on a limit contact, where the true position is known mechanically.
- `void rampTick()` — Advance the acceleration ramp one step.
  - Note: Called by `SimStepEngine::service()` on the `SIMSTEP_RAMP_MS` cadence. Public only so the engine can reach it; sketches do not call this.
- `bool consumeTouch()` — Report and clear this pass's `jog()` flag.
  - Returns: `true` if `jog()` was called since the previous service pass.
  - Note: Called by `SimStepEngine::service(),` which stops any axis that answers

### Public Variables

- `*       Public only so the engine can reach it` — Advance the acceleration ramp one step.

### Example sketch: trim_2axis.ino

```cpp
#include <Arduino.h>
#include <config.h>
//==========================================================================================================

// SimStack / Panel Info
// --------------------------
SIMSTACK_CODE(TR2);                                                 // 3 characters, unique on the network
SIMSTACK_DESCRIPTION(Cyclic Trim);                                  // shown in the Router

SIMSTACK_IP(192,168,25,150);                                        // IP address of this SimStack
SERVER_IP(192,168,25,60);                                           // IP of the simulator server
SERVER_PORT(10748);                                                 // server port

SIMSTACK_ADDON_INPUT_BOARDS(1);                                     // -> NUM_MCPS = 3 (chips 0,1,2 must all be fitted)
SIMSTACK_ADDON_OUTPUT_BOARDS(0);                                    // no TLC5940 — this is what frees Timer1/Timer2

#define ANALOG                                                      // onboard analog reporting
#define HARD_RESET_D6                                               // REQUIRED: without a HARD_RESET_* the reset path
                                                                    // references Tlc.set(), which links Tlc5940.o and
                                                                    // takes Timer1 and Timer2 back off the step engine.
// Deliberately NOT defined: LIGHTS, OUTPUTS (would pull in the TLC5940), SWITCHES (no buttons on this board).

 /********************************************************************************************************
 *  CORE SYSTEM INCLUDES - DO NOT EDIT!                                                                  *
 *********************************************************************************************************/
 #include <SPI.h>
 #include <Ethernet.h>
 #include <EthernetClient.h>
 #include <EEPROM.h>
 #include <utility/w5100.h>
 #include <PSXCommon.h>
 #include <PSXPower.h>
 #include <PSXMCP23S17.h>
 #include <PSXSwitch.h>
 #include <PSXAnalog.h>
 #include <PSXArray.h>
 #include <PSXInput.h>
 #include <SimStepper.h>
 /*******************************************************************************************************/

QS_VAR_ARRAY {};
QI_VAR_ARRAY {};
QH_VAR_ARRAY {};

//==========================================================================================================
// HARDWARE MAP
//==========================================================================================================

const byte TRIM_CHIP  = 1;                                          // trim switches on its port A, DIR/ENA on its port B
const byte LIMIT_CHIP = 2;                                          // limit switches on its port A

// Trim switch bits — chip 1 port A, which appears in bits 0-7 of Chip[1].port()
const byte SW_PITCH_UP = 0;
const byte SW_PITCH_DN = 1;
const byte SW_ROLL_R   = 2;
const byte SW_ROLL_L   = 3;

// Limit switch bits — chip 2 port A, bits 0-7 of Chip[2].port()
const byte LIM_PITCH_NEG = 0;
const byte LIM_PITCH_POS = 1;
const byte LIM_ROLL_NEG  = 2;
const byte LIM_ROLL_POS  = 3;

// Travel in steps from centre to each mechanical stop — used to re-datum on a limit contact
const int32_t TRAVEL_STEPS = 12000;

// Onboard analog pins — A6 and A7 are analog-input-only, so STEP can never want them
const byte AN_PITCH = 6;
const byte AN_ROLL  = 7;

// Q codes reported to the simulator (Qh<code>=<0..1023>)
uint16_t QhCyclicPitch = 500;
uint16_t QhCyclicRoll  = 501;

//==========================================================================================================
// OBJECTS
//==========================================================================================================

//                    STEP  DIR  ENA
SimStepper TrimPitch( A0,    0,   4 );
SimStepper TrimRoll ( A1,    1,   5 );

// Onboard-analog constructor: PSXAnalog(type, pin, qcode). CHECK_ANALOG_INPUT() reads the pin with
// analogRead() and sends only when the value has actually moved.
PSXAnalog  CyclicPitch(RAW, AN_PITCH, &QhCyclicPitch);
PSXAnalog  CyclicRoll (RAW, AN_ROLL,  &QhCyclicRoll);

uint16_t trimBits  = 0xFFFF;                                        // last level read of the trim chip (idle = all high)
uint16_t limitBits = 0xFFFF;
uint32_t lastSample = 0;

const uint16_t SAMPLE_MS = 5;                                       // switch/limit polling cadence

//==========================================================================================================
// HELPERS
//==========================================================================================================

// Latch or clear an axis's end-of-travel state from its two limit switches (active low).
// On contact the step counter is re-datumed: the hardware cut-out disables the driver while the
// engine keeps counting pulses, so without this the reported position would drift every time.
void serviceLimit(SimStepper &axis, uint16_t bits, byte negBit, byte posBit)
{
    if ((bits & ((uint16_t)1 << negBit)) == 0) {
        axis.onLimit(-1);
        axis.setPosition(-TRAVEL_STEPS);
    } else if ((bits & ((uint16_t)1 << posBit)) == 0) {
        axis.onLimit(1);
        axis.setPosition(TRAVEL_STEPS);
    } else {
        axis.onLimit(0);
    }
}

//==========================================================================================================
// SETUP
//==========================================================================================================
void setup()
{
    SETUP_INIT();                                                   // stop watchdog, read EEPROM, SPI.begin()

    continueSetup();                                                // instantiate the MCP23S17 chips (all 3 must be fitted)

    // Chips 1 and 2 are polled, not interrupt-driven. Disabling interrupt-on-change keeps them off
    // the shared INT line so only chip 0 can assert it — which means processInterrupts() can never
    // be handed a pin index beyond the Inputs[] array. It also makes the trim state level-based
    // rather than edge-based, which is what a hold-to-run control needs.
    Chip[TRIM_CHIP].writeByte(PSXMCP23S17::GPINTENA, 0x00);
    Chip[LIMIT_CHIP].writeByte(PSXMCP23S17::GPINTENA, 0x00);

    SimStepEngine::begin(&Chip[TRIM_CHIP]);                         // Timer2 + the DIR/ENA output port

    TrimPitch.init();
    TrimPitch.setRunRate(1200);                                     // steps/s once up to speed
    TrimPitch.setRamp(9000);                                        // steps/s/s — a loaded jackscrew will stall without this
    TrimPitch.setArmDelay(10);                                      // ms for DIR/ENA to settle before the first pulse

    TrimRoll.init();
    TrimRoll.setRunRate(1200);
    TrimRoll.setRamp(9000);
    TrimRoll.setArmDelay(10);

    SETUP_ANALOG_INPUTS();                                          // ADC prescaler for the onboard analogs
    analog_AntiJitter = 4;                                          // pot dead-band, in ADC counts

    SETUP_NETWORKING();                                             // start the Ethernet client
    SETUP_WATCHDOG();                                               // 8 s watchdog

    if (SimStepEngine::error()) {                                   // STEP pins on different ports, or too many axes
        client.println(F("*SIMSTEP CONFIG ERROR*"));
    }
}

//==========================================================================================================
// MAIN LOOP
//
// The trim switches are read by LEVEL on a 5 ms cadence rather than by interrupt. That is deliberate:
// GetInterruptData() returns only the first changed pin it finds, so two axes released in the same
// window would report just one — and for a hold-to-run motor control, a missed release is the one
// failure that matters. A level read is self-correcting and costs a single ~8 us SPI transaction.
//
// jog() must be called for every axis on every pass. An axis not commanded in a pass is stopped by
// the next service(), and if the loop stalls entirely the engine's deadman stops everything within
// SIMSTEP_DEADMAN_MS.
//
// CHECK_ANALOG_INPUT() blocks for one conversion, about 50 us at the prescaler SETUP_ANALOG_INPUTS()
// sets, and only every update_Delay (50 ms) per input. That is nothing against the 50 ms deadman, and
// the step ISR keeps pulsing right through it.
//==========================================================================================================
void loop()
{
    CHECK_FOR_NETWORK_DATA();

    if (dataAvailable) {
        CHECK_SYSTEM_COMMANDS {
            UPDATE_SYSTEM();
            CHECK_SIT_LOAD_BASIC();
        }
    }

    // ---- sample the trim and limit switches -------------------------------------------------
    if ((uint32_t)(millis() - lastSample) >= SAMPLE_MS) {
        lastSample = millis();
        trimBits   = Chip[TRIM_CHIP].port();
        limitBits  = Chip[LIMIT_CHIP].port();

        serviceLimit(TrimPitch, limitBits, LIM_PITCH_NEG, LIM_PITCH_POS);
        serviceLimit(TrimRoll,  limitBits, LIM_ROLL_NEG,  LIM_ROLL_POS);
    }

    // ---- command the axes -------------------------------------------------------------------
    TrimPitch.jog(simstepDirFrom(trimBits, SW_PITCH_UP, SW_PITCH_DN));
    TrimRoll .jog(simstepDirFrom(trimBits, SW_ROLL_R,   SW_ROLL_L));

    SimStepEngine::service();                                       // deadman, ramps, one batched SPI write

    // ---- report control position ------------------------------------------------------------
    CHECK_ANALOG_INPUT(CyclicPitch);
    CHECK_ANALOG_INPUT(CyclicRoll);

    RESET_WATCHDOG();
}
```

### Example sketch: trim_4axis.ino

```cpp
#include <Arduino.h>
#include <config.h>
//==========================================================================================================

// SimStack / Panel Info
// --------------------------
SIMSTACK_CODE(TR4);                                                 // 3 characters, unique on the network
SIMSTACK_DESCRIPTION(Helicopter Trim);                              // shown in the Router

SIMSTACK_IP(192,168,25,151);                                        // IP address of this SimStack
SERVER_IP(192,168,25,60);                                           // IP of the simulator server
SERVER_PORT(10748);                                                 // server port

SIMSTACK_ADDON_INPUT_BOARDS(1);                                     // -> NUM_MCPS = 3 (chips 0,1,2 must all be fitted)
SIMSTACK_ADDON_OUTPUT_BOARDS(0);                                    // no TLC5940 — this is what frees Timer1/Timer2

#define ANALOG                                                      // onboard analog reporting
#define HARD_RESET_D6                                               // REQUIRED — see the note in trim_2axis.ino
// Deliberately NOT defined: LIGHTS, OUTPUTS (would pull in the TLC5940), SWITCHES (no buttons on this board).

 /********************************************************************************************************
 *  CORE SYSTEM INCLUDES - DO NOT EDIT!                                                                  *
 *********************************************************************************************************/
 #include <SPI.h>
 #include <Ethernet.h>
 #include <EthernetClient.h>
 #include <EEPROM.h>
 #include <utility/w5100.h>
 #include <PSXCommon.h>
 #include <PSXPower.h>
 #include <PSXMCP23S17.h>
 #include <PSXSwitch.h>
 #include <PSXAnalog.h>
 #include <PSXArray.h>
 #include <PSXInput.h>
 #include <SimStepper.h>
 /*******************************************************************************************************/

QS_VAR_ARRAY {};
QI_VAR_ARRAY {};
QH_VAR_ARRAY {};

//==========================================================================================================
// HARDWARE MAP
//==========================================================================================================

const byte TRIM_CHIP  = 1;                                          // trim switches on port A, DIR/ENA on port B
const byte LIMIT_CHIP = 2;                                          // limit switches on port A

// Trim switch bits — chip 1 port A, which appears in bits 0-7 of Chip[1].port()
const byte SW_PITCH_UP  = 0;
const byte SW_PITCH_DN  = 1;
const byte SW_ROLL_R    = 2;
const byte SW_ROLL_L    = 3;
const byte SW_YAW_R     = 4;
const byte SW_YAW_L     = 5;
const byte SW_COLL_UP   = 6;
const byte SW_COLL_DN   = 7;

// Limit switch bits — chip 2 port A, bits 0-7 of Chip[2].port()
const byte LIM_PITCH_NEG = 0;
const byte LIM_PITCH_POS = 1;
const byte LIM_ROLL_NEG  = 2;
const byte LIM_ROLL_POS  = 3;
const byte LIM_YAW_NEG   = 4;
const byte LIM_YAW_POS   = 5;
const byte LIM_COLL_NEG  = 6;
const byte LIM_COLL_POS  = 7;

// Travel in steps from centre to each mechanical stop — used to re-datum on a limit contact
const int32_t TRAVEL_STEPS = 12000;

// Onboard analog pins — A6 and A7 are analog-input-only, so STEP can never want them.
// Collective and pedal positions are not sensed on this build: see the header note.
const byte AN_PITCH = 6;
const byte AN_ROLL  = 7;

// Q codes reported to the simulator (Qh<code>=<0..1023>)
uint16_t QhCyclicPitch = 500;
uint16_t QhCyclicRoll  = 501;

//==========================================================================================================
// OBJECTS
//==========================================================================================================

//                    STEP  DIR  ENA
SimStepper TrimPitch( A0,    0,   4 );
SimStepper TrimRoll ( A1,    1,   5 );
SimStepper TrimYaw  ( A2,    2,   6 );
SimStepper TrimColl ( A3,    3,   7 );

// Onboard-analog constructor: PSXAnalog(type, pin, qcode). CHECK_ANALOG_INPUT() reads the pin with
// analogRead() and sends only when the value has actually moved.
PSXAnalog  CyclicPitch(RAW, AN_PITCH, &QhCyclicPitch);
PSXAnalog  CyclicRoll (RAW, AN_ROLL,  &QhCyclicRoll);

uint16_t trimBits  = 0xFFFF;                                        // last level read (idle = all high, pull-ups)
uint16_t limitBits = 0xFFFF;
uint32_t lastSample = 0;

const uint16_t SAMPLE_MS = 5;                                       // switch/limit polling cadence

//==========================================================================================================
// HELPERS
//==========================================================================================================

// Latch or clear an axis's end-of-travel state from its two limit switches (active low).
// On contact the step counter is re-datumed. This matters because end-of-travel is protected by a
// hardware cut-out in the ENA chain: the driver is disabled while the engine keeps issuing pulses,
// so the counted position would otherwise drift a little on every contact.
void serviceLimit(SimStepper &axis, uint16_t bits, byte negBit, byte posBit)
{
    if ((bits & ((uint16_t)1 << negBit)) == 0) {
        axis.onLimit(-1);
        axis.setPosition(-TRAVEL_STEPS);
    } else if ((bits & ((uint16_t)1 << posBit)) == 0) {
        axis.onLimit(1);
        axis.setPosition(TRAVEL_STEPS);
    } else {
        axis.onLimit(0);
    }
}

//==========================================================================================================
// SETUP
//==========================================================================================================
void setup()
{
    SETUP_INIT();                                                   // stop watchdog, read EEPROM, SPI.begin()

    continueSetup();                                                // instantiate the MCP23S17 chips (all 3 must be fitted)

    // Chips 1 and 2 are polled, not interrupt-driven — see the note above loop().
    Chip[TRIM_CHIP].writeByte(PSXMCP23S17::GPINTENA, 0x00);
    Chip[LIMIT_CHIP].writeByte(PSXMCP23S17::GPINTENA, 0x00);

    SimStepEngine::begin(&Chip[TRIM_CHIP]);                         // Timer2 + the DIR/ENA output port

    TrimPitch.init();  TrimPitch.setRunRate(1200);  TrimPitch.setRamp(9000);
    TrimRoll .init();  TrimRoll .setRunRate(1200);  TrimRoll .setRamp(9000);
    TrimYaw  .init();  TrimYaw  .setRunRate(900);   TrimYaw  .setRamp(7000);
    TrimColl .init();  TrimColl .setRunRate(900);   TrimColl .setRamp(7000);

    TrimColl.setInvertDir(true);                                    // collective jackscrew is handed the other way

    SETUP_ANALOG_INPUTS();                                          // ADC prescaler for the onboard analogs
    analog_AntiJitter = 4;                                          // pot dead-band, in ADC counts

    SETUP_NETWORKING();                                             // start the Ethernet client
    SETUP_WATCHDOG();                                               // 8 s watchdog

    if (SimStepEngine::error()) {                                   // STEP pins on different ports, or too many axes
        client.println(F("*SIMSTEP CONFIG ERROR*"));
    }
}

//==========================================================================================================
// MAIN LOOP
//
// The trim switches are read by LEVEL on a 5 ms cadence rather than by interrupt. GetInterruptData()
// returns only the first changed pin it finds, so two axes released in the same window would report
// just one — and for a hold-to-run motor control a missed release is the one failure that matters.
// A level read is self-correcting and costs a single ~8 us SPI transaction.
//
// jog() must be called for every axis on every pass. An axis not commanded in a pass is stopped by
// the next service(); if the loop stalls entirely (the classic case is ethernetConnect() spinning on
// a dropped link) the engine's deadman stops everything within SIMSTEP_DEADMAN_MS.
//
// CHECK_ANALOG_INPUT() blocks for one conversion, about 50 us at the prescaler SETUP_ANALOG_INPUTS()
// sets, and only every update_Delay (50 ms) per input. That is nothing against the 50 ms deadman, and
// the step ISR keeps pulsing right through it — the ADC reads A6/A7 without touching PORTC's outputs.
//==========================================================================================================
void loop()
{
    CHECK_FOR_NETWORK_DATA();

    if (dataAvailable) {
        CHECK_SYSTEM_COMMANDS {
            UPDATE_SYSTEM();
            CHECK_SIT_LOAD_BASIC();
        }
    }

    // ---- sample the trim and limit switches -------------------------------------------------
    if ((uint32_t)(millis() - lastSample) >= SAMPLE_MS) {
        lastSample = millis();
        trimBits   = Chip[TRIM_CHIP].port();
        limitBits  = Chip[LIMIT_CHIP].port();

        serviceLimit(TrimPitch, limitBits, LIM_PITCH_NEG, LIM_PITCH_POS);
        serviceLimit(TrimRoll,  limitBits, LIM_ROLL_NEG,  LIM_ROLL_POS);
        serviceLimit(TrimYaw,   limitBits, LIM_YAW_NEG,   LIM_YAW_POS);
        serviceLimit(TrimColl,  limitBits, LIM_COLL_NEG,  LIM_COLL_POS);
    }

    // ---- command the axes -------------------------------------------------------------------
    TrimPitch.jog(simstepDirFrom(trimBits, SW_PITCH_UP, SW_PITCH_DN));
    TrimRoll .jog(simstepDirFrom(trimBits, SW_ROLL_R,   SW_ROLL_L));
    TrimYaw  .jog(simstepDirFrom(trimBits, SW_YAW_R,    SW_YAW_L));
    TrimColl .jog(simstepDirFrom(trimBits, SW_COLL_UP,  SW_COLL_DN));

    SimStepEngine::service();                                       // deadman, ramps, one batched SPI write

    // ---- report control position ------------------------------------------------------------
    CHECK_ANALOG_INPUT(CyclicPitch);
    CHECK_ANALOG_INPUT(CyclicRoll);

    RESET_WATCHDOG();
}
```

---

## SimSynchro
*From: SimSynchro.h*

SPI driver for the SimStack Synchro Resolver addon board.

### Methods

- `void init(byte en=15)` — Initialise CS and RFLAG pins and enable synchro inputs.
  - `en`: Bitmask of inputs to enable (bits 3:0, default 0x0F = all four).
  - Note: SPI must already be started by the sketch before calling this.
- `void enableInputs(byte ops)` — Enable or disable individual synchro input channels.
  - `ops`: Bitmask of channels to enable (bit 0 = channel 0, …, bit 3 = channel 3).
- `bool changed()` — Test whether any synchro input has changed since the last read.
  - Returns: `true` if the RFLAG pin is asserted (reads PINC directly on AVR).
- `void getStatus()` — Read four status bytes from the board into `SRData[].`
- `void setTolerance(uint16_t tol0, uint16_t tol1, uint16_t tol2, uint16_t tol3)` — Set the change-detection tolerance for each synchro input.
  - `tol0`: Tolerance for input 0 (degrees × 10; e.g. 15 = 1.5°).
  - `tol1`: Tolerance for input 1.
  - `tol2`: Tolerance for input 2.
  - `tol3`: Tolerance for input 3.
- `void setOutputs(uint16_t angle1, uint16_t angle2)` — Drive both synchro resolver outputs to the specified angles.
  - `angle1`: Output 1 angle in degrees × 10 (0–3599).
  - `angle2`: Output 2 angle in degrees × 10 (0–3599).
  - Note: The high bit of the 16-bit word sent for each output encodes the enable flag from `opEnable[].`
- `void setConfig(byte _setItem, uint16_t _value)` — Write a board configuration item.
  - `_setItem`: Configuration item identifier (board-defined).
  - `_value`: 16-bit value to write.
- `uint16_t getConfig(byte _getItem)` — Read a board configuration item.
  - `_getItem`: Configuration item identifier (board-defined).
  - Returns: 16-bit configuration value.
- `byte readInputs()` — Read all synchro input angles from the board.
  - Returns: Status byte: top 4 bits indicate which channels changed.
  - Note: Updated angle values are placed in `inputAngle[0..3].`

### Example sketch: synchro_read.ino

```cpp
#include <SPI.h>
#include <SimSynchro.h>

/** Synchro board on A1 (CS, PORTC bit 1) and A2 (RFLAG, PORTC bit 2). */
SimSynchro synchro(15, 16);

void setup()
{
    Serial.begin(9600);
    SPI.begin();
    synchro.init();                       /* enables all 4 inputs */
    synchro.setTolerance(5, 5, 5, 5);    /* 0.5° tolerance per input */
}

void loop()
{
    if (synchro.changed()) {
        synchro.readInputs();
        for (int i = 0; i < 4; i++) {
            Serial.print("Input ");
            Serial.print(i);
            Serial.print(": ");
            Serial.print(synchro.inputAngle[i] / 10);
            Serial.print(".");
            Serial.println(synchro.inputAngle[i] % 10);
        }
    }
    synchro.setOutputs(synchro.inputAngle[0], synchro.inputAngle[1]);
    delay(50);
}
```

---

## SimUdp
*From: SimUdp.h*

One W5500 socket in UDP mode: unicast/multicast send and receive.

### Methods

- `bool begin(uint8_t sock, uint16_t port)` — Open a unicast UDP socket bound to a local port.
  - `sock`: W5500 socket index (0..SIMNET_MAX_SOCKETS-1).
  - `port`: Local UDP port to bind.
  - Returns: true if the socket reached the UDP state.
- `void stop()` — Close the socket.
- `bool isOpen()` — True while the socket is open in UDP mode.
- `uint16_t sendTo(const uint8_t *buf, uint16_t len, const uint8_t ip[4], uint16_t port)` — Send a datagram to a remote host.
  - `buf`: Payload.
  - `len`: Payload length.
  - `ip`: Destination IPv4 address.
  - `port`: Destination UDP port.
  - Returns: Bytes queued for transmission (0 on error / socket not open).
- `int available()` — Bytes waiting to be read on the socket (0 if none).
- `int recvFrom(uint8_t *buf, uint16_t cap, uint8_t srcIp[4], uint16_t *srcPort)` — Receive one datagram.
  - `buf`: Destination buffer; should be >= SIMUDP_RX_BUF (2 KB) — see file notes.
  - `cap`: Capacity of `buf.`
  - `srcIp`: Filled with the sender's IPv4 address (4 bytes).
  - `srcPort`: Filled with the sender's UDP port (may be 0 to ignore).
  - Returns: Datagram length, 0 if none waiting, -1 on error.

### Example sketch: Udp_SendReceive.ino

```cpp
#include <Ethernet.h>
#include <SimUdp.h>

byte mac[] = { 0xDE, 0xAD, 0xBE, 0xEF, 0xFE, 0xED };
byte ip[]  = { 192, 168, 1, 240 };

SimUdp udp;
static const uint16_t LOCAL_PORT = 5005;

void setup() {
  Serial.begin(115200);
  delay(100);
  Ethernet.begin(mac, IPAddress(ip[0], ip[1], ip[2], ip[3]));
  if (udp.begin(2, LOCAL_PORT)) Serial.println("UDP open on socket 2, port 5005");
  else                          Serial.println("udp.begin() failed");
}

void loop() {
  static uint8_t buf[SIMUDP_RX_BUF];
  uint8_t  srcIp[4];
  uint16_t srcPort;

  int n = udp.recvFrom(buf, sizeof(buf), srcIp, &srcPort);
  if (n > 0) {
    Serial.print("RX "); Serial.print(n); Serial.print(" bytes from ");
    Serial.print(srcIp[0]); Serial.print('.'); Serial.print(srcIp[1]); Serial.print('.');
    Serial.print(srcIp[2]); Serial.print('.'); Serial.print(srcIp[3]);
    Serial.print(':'); Serial.println(srcPort);
    udp.sendTo(buf, (uint16_t)n, srcIp, srcPort);   // echo
  }
}
```

---

## SimWebServer
*From: SimWebServer.h*

HTTP/1.1 server that serves one page and upgrades WebSocket clients; exposes the WS as a Stream.

### Methods

- `void service()` — Pump the server: accept, serve the page, run the WS handshake, decode WS frames and reclaim drained sockets back to LISTEN. Call frequently.
  - Note: The socket-reclaim step is essential on a small pool: `disconnect()` leaves a socket in FIN_WAIT/TIME_WAIT (not CLOSED), so without forcing drained sockets back to LISTEN the pool would empty and the next connection (e.g. the WebSocket) would have nowhere to land.
- `bool hasClient()` — True while a WebSocket client is connected (ESTABLISHED).
- `size_t write(uint8_t b)` — Send a single byte as a WebSocket text frame (prefer sendText/print for whole strings).
- `size_t write(const uint8_t *buf, size_t n)` — Send a buffer as one WebSocket text frame.

### Public Variables

- `uint8_t count`

### Example sketch: Web_HelloServer.ino

```cpp
#include <Ethernet.h>      // W5500 raw socket layer + Ethernet.begin()
#include <SimWebServer.h>

byte mac[] = { 0xDE, 0xAD, 0xBE, 0xEF, 0xFE, 0xED };
byte ip[]  = { 192, 168, 1, 240 };

static const char PAGE[] =
  "<!DOCTYPE html><html><head><meta charset='utf-8'>"
  "<title>SimNet Hello</title></head><body>"
  "<h1>Hello from SimNet</h1><p>Served by SimWebServer on an STM32 W5500.</p>"
  "</body></html>";

SimWebServer web;

void setup() {
  Serial.begin(115200);            // USB CDC on STM32
  delay(100);
  Ethernet.begin(mac, IPAddress(ip[0], ip[1], ip[2], ip[3]));
  if (web.begin(PAGE)) {
    Serial.print("HTTP server up at http://");
    Serial.print(ip[0]); Serial.print('.'); Serial.print(ip[1]); Serial.print('.');
    Serial.print(ip[2]); Serial.print('.'); Serial.println(ip[3]);
  } else {
    Serial.println("web.begin() failed (socket budget)");
  }
}

void loop() {
  web.service();                   // accept connections + serve the page
}
```

### Example sketch: Web_WebSocketEcho.ino

```cpp
#include <Ethernet.h>
#include <SimWebServer.h>

byte mac[] = { 0xDE, 0xAD, 0xBE, 0xEF, 0xFE, 0xED };
byte ip[]  = { 192, 168, 1, 240 };

static const char PAGE[] =
  "<!DOCTYPE html><html><head><meta charset='utf-8'>"
  "<title>SimNet WS Echo</title></head><body>"
  "<h1>SimNet WebSocket Echo</h1>"
  "<input id='i' placeholder='type, then Enter'"
  " onkeydown=\"if(event.key==='Enter'){ws.send(this.value+'\\n');this.value='';}\">"
  "<pre id='o'></pre>"
  "<script>"
  "var ws=new WebSocket('ws://'+location.host+'/');"
  "ws.onmessage=function(e){document.getElementById('o').textContent+=e.data;};"
  "</script></body></html>";

SimWebServer web;

void setup() {
  Serial.begin(115200);
  delay(100);
  Ethernet.begin(mac, IPAddress(ip[0], ip[1], ip[2], ip[3]));
  web.begin(PAGE);
  Serial.println("WebSocket echo server up");
}

void loop() {
  web.service();

  if (web.newClient()) {
    web.sendText("Connected to SimNet echo server\n");
  }

  // Echo inbound bytes (Arduino Stream interface) back to the browser.
  while (web.available()) {
    int c = web.read();
    if (c >= 0) web.write((uint8_t)c);
  }
}
```

---

## SimWebSocket
*From: SimWebSocket.h*

One RFC 6455 WebSocket client: handshake helper, frame decode/encode and inbound byte queue.

### Methods

- `void reset()` — Clear all state (no client, empty queue). Called by SimWebServer::begin.
- `static void computeAccept(const char *key, char *acceptOut)` — Compute the RFC 6455 `Sec-WebSocket-Accept` value for a client key.
  - `key`: The `Sec-WebSocket-Key` header value from the client request.
  - `acceptOut`: Output buffer for the Base64 accept string; must be >= 29 bytes.
  - Note: Static so SimWebServer can compute the handshake before a socket is attached. Concatenates the magic GUID, runs SHA-1, Base64-encodes.
- `void attach(int sock)` — Take ownership of an upgraded socket as the active WebSocket client.
  - `sock`: W5500 socket index the handshake completed on.
- `void detach()` — Drop the active client (does not itself close the socket).
- `bool consumeNew()` — Return true exactly once after a fresh handshake (used to (re)send a greeting).
- `void service(int n)` — Decode `n` bytes waiting on the attached socket.
  - `n`: Number of bytes the W5500 reports as received on the socket.
  - Note: Text payload bytes are pushed to the inbound queue; a ping is answered with a pong; a close frame is acknowledged, the socket disconnected and the client detached. Frames with a 64-bit length are ignored.
- `void sendText(const char *s, unsigned int len)` — Send a UTF-8 text frame to the client (no-op if none). `len` is capped at 2000.
- `int read()` — Pop the next inbound byte, or -1 if the queue is empty.

### Public Variables

- `*       with a pong` — Decode `n` bytes waiting on the attached socket.

### Example sketch: Web_WebSocketEcho.ino

```cpp
#include <Ethernet.h>
#include <SimWebServer.h>

byte mac[] = { 0xDE, 0xAD, 0xBE, 0xEF, 0xFE, 0xED };
byte ip[]  = { 192, 168, 1, 240 };

static const char PAGE[] =
  "<!DOCTYPE html><html><head><meta charset='utf-8'>"
  "<title>SimNet WS Echo</title></head><body>"
  "<h1>SimNet WebSocket Echo</h1>"
  "<input id='i' placeholder='type, then Enter'"
  " onkeydown=\"if(event.key==='Enter'){ws.send(this.value+'\\n');this.value='';}\">"
  "<pre id='o'></pre>"
  "<script>"
  "var ws=new WebSocket('ws://'+location.host+'/');"
  "ws.onmessage=function(e){document.getElementById('o').textContent+=e.data;};"
  "</script></body></html>";

SimWebServer web;

void setup() {
  Serial.begin(115200);
  delay(100);
  Ethernet.begin(mac, IPAddress(ip[0], ip[1], ip[2], ip[3]));
  web.begin(PAGE);
  Serial.println("WebSocket echo server up");
}

void loop() {
  web.service();

  if (web.newClient()) {
    web.sendText("Connected to SimNet echo server\n");
  }

  // Echo inbound bytes (Arduino Stream interface) back to the browser.
  while (web.available()) {
    int c = web.read();
    if (c >= 0) web.write((uint8_t)c);
  }
}
```

---

## SoftwareSerial
*From: SoftwareSerial.h*

### Methods

- `void begin(long speed)`
- `bool listen()`
- `void end()`
- `bool stopListening()`
- `int peek()`
- `virtual size_t write(uint8_t byte)`
- `virtual int read()`
- `virtual int available()`
- `virtual void flush()`

### Example sketch: SoftwareSerialExample.ino

```cpp
#include <SoftwareSerial.h>

SoftwareSerial mySerial(10, 11); // RX, TX

void setup() {
  // Open serial communications and wait for port to open:
  Serial.begin(57600);
  while (!Serial) {
    ; // wait for serial port to connect. Needed for native USB port only
  }

  Serial.println("Goodnight moon!");

  // set the data rate for the SoftwareSerial port
  mySerial.begin(4800);
  mySerial.println("Hello, world?");
}

void loop() { // run over and over
  if (mySerial.available()) {
    Serial.write(mySerial.read());
  }
  if (Serial.available()) {
    mySerial.write(Serial.read());
  }
}
```

### Example sketch: TwoPortReceive.ino

```cpp
#include <SoftwareSerial.h>
// software serial #1: RX = digital pin 10, TX = digital pin 11
SoftwareSerial portOne(10, 11);

// software serial #2: RX = digital pin 8, TX = digital pin 9
// on the Mega, use other pins instead, since 8 and 9 don't work on the Mega
SoftwareSerial portTwo(8, 9);

void setup() {
  // Open serial communications and wait for port to open:
  Serial.begin(9600);
  while (!Serial) {
    ; // wait for serial port to connect. Needed for native USB port only
  }

  // Start each software serial port
  portOne.begin(9600);
  portTwo.begin(9600);
}

void loop() {
  // By default, the last intialized port is listening.
  // when you want to listen on a port, explicitly select it:
  portOne.listen();
  Serial.println("Data from port one:");
  // while there is data coming in, read it
  // and send to the hardware serial port:
  while (portOne.available() > 0) {
    char inByte = portOne.read();
    Serial.write(inByte);
  }

  // blank line to separate data from the two ports:
  Serial.println();

  // Now listen on the second port
  portTwo.listen();
  // while there is data coming in, read it
  // and send to the hardware serial port:
  Serial.println("Data from port two:");
  while (portTwo.available() > 0) {
    char inByte = portTwo.read();
    Serial.write(inByte);
  }

  // blank line to separate data from the two ports:
  Serial.println();
}
```

---

## SpacebrewYun
*From: SpacebrewYun.h*

### Methods

- `void addPublish(const String&, const String&)`
- `void addSubscribe(const String&, const String&)`
- `void connect(String, int)`
- `void monitor()`
- `void onMessage()`
- `void onConfirm()`
- `boolean connected()`
- `void send(const String&, const String&)`
- `void verbose(boolean)`
- `void onOpen(OnSBOpen function)`
- `void onClose(OnSBClose function)`
- `void onRangeMessage(OnRangeMessage function)`
- `void onStringMessage(OnStringMessage function)`
- `void onBooleanMessage(OnBooleanMessage function)`
- `void onCustomMessage(OnCustomMessage function)`
- `void onError(OnSBError function)`

---

## Speed_Trig
*From: SpeedTrig.h*

### Methods

- `int radToMicro(float rad)`
- `int floatToInt(float input)`
- `float sin(int deg)`
- `float cos(int deg)`

---

## Tlc5940
*From: Tlc5940.h*

standard Arduino Servo library on separate pins. On STM32 it is driven via SPI DMA.

### Methods

- `void init(uint16_t initialValue = 0)`
- `void clear(void)`
- `uint8_t update(void)`
- `void set(TLC_CHANNEL_TYPE channel, uint16_t value)`
- `uint16_t get(TLC_CHANNEL_TYPE channel)`
- `void setAll(uint16_t value)`

---

## TwoWire
*From: Wire.h*

### Methods

- `void begin()`
- `void begin(uint8_t)`
- `void begin(int)`
- `void end()`
- `void setClock(uint32_t)`
- `void setWireTimeout(uint32_t timeout = 25000, bool reset_with_timeout = false)`
- `bool getWireTimeoutFlag(void)`
- `void clearWireTimeoutFlag(void)`
- `void beginTransmission(uint8_t)`
- `void beginTransmission(int)`
- `uint8_t endTransmission(void)`
- `uint8_t endTransmission(uint8_t)`
- `uint8_t requestFrom(uint8_t, uint8_t)`
- `uint8_t requestFrom(uint8_t, uint8_t, uint8_t)`
- `uint8_t requestFrom(uint8_t, uint8_t, uint32_t, uint8_t, uint8_t)`
- `uint8_t requestFrom(int, int)`
- `uint8_t requestFrom(int, int, int)`
- `virtual size_t write(uint8_t)`
- `virtual size_t write(const uint8_t *, size_t)`
- `virtual int available(void)`
- `virtual int read(void)`
- `virtual int peek(void)`
- `virtual void flush(void)`

---

## sx1509Class
*From: sx1509_library.h*

### Methods

- `byte init(void)`
- `void reset(bool hardware)`
- `void pinDir(byte pin, byte inOut)`
- `void writePin(byte pin, byte highLow)`
- `byte readPin(byte pin)`
- `void ledDriverInit(byte pin, byte freq = 1, bool log = 0)`
- `void pwm(byte pin, byte iOn)`
- `void keypad(byte rows, byte columns, byte sleepTime = 0, byte scanTime = 0)`
- `unsigned int readKeyData()`
- `void sync(void)`
- `void debounceConfig(byte configVaule)`
- `void debounceEnable(byte pin)`
- `void enableInterrupt(byte pin, byte riseFall)`
- `unsigned int interruptSource(void)`

### Public Variables

- `byte interruptPin`
- `byte onIntensity`
- `byte oscFreqOut`

### Example sketch: sx1509_digitalReadWrite.ino

```cpp
#include <Wire.h>  // Wire.h library is required to use SX1509 lib
#include <sx1509_library.h>  // Include the SX1509 library

// Uncomment one of the four lines to match your SX1509's address
//  pin selects. SX1509 breakout defaults to [0:0] (0x3E).
const byte SX1509_ADDRESS = 0x3E;  // SX1509 I2C address (00)
//const byte SX1509_ADDRESS = 0x3F;  // SX1509 I2C address (01)
//const byte SX1509_ADDRESS = 0x70;  // SX1509 I2C address (10)
//const byte SX1509_ADDRESS = 0x71;  // SX1509 I2C address (11)

// Pin definitions, not actually used in this example
const byte interruptPin = 2;
const byte resetPin = 8;

// Create a new sx1509Class object. You can make it with all
// of the above pins:
//sx1509Class sx1509(SX1509_ADDRESS, resetPin, interruptPin);
// Or make an sx1509 object with just the SX1509 I2C address:
sx1509Class sx1509(SX1509_ADDRESS);

// SX1509 pin defintions:
const byte buttonPin = 1;
const byte ledPin = 14;

void setup()
{
  Serial.begin(9600);
  sx1509.init();  // Initialize the SX1509, does Wire.begin()
  sx1509.pinDir(buttonPin, INPUT);  // Set SX1509 pin 1 as an input
  sx1509.writePin(buttonPin, HIGH);  // Activate pull-up
  sx1509.pinDir(ledPin, OUTPUT);  // Set SX1509 pin 14 as an output

  // Blink pin 14 a few times
  for (int i=0; i<5; i++)
  {
    sx1509.writePin(ledPin, LOW);  // Write pin LOW
    delay(100);
    sx1509.writePin(ledPin, HIGH);  // Write pin HIGH
    delay(100);
  }
}

void loop()
{
  int buttonValue = sx1509.readPin(buttonPin);  // read pin 1 status

  if (buttonValue == 1)  // by default pin 14 should be high
    sx1509.writePin(ledPin, LOW);  // turn pin off
  else
    sx1509.writePin(ledPin, HIGH);  // turn pin on
}
```

### Example sketch: sx1509_interruptDebounce.ino

```cpp
#include <Wire.h>  // Wire.h library is required to use SX1509 lib
#include <sx1509_library.h>  // Include the SX1509 library

// Uncomment one of the four lines to match your SX1509's address
//  pin selects. SX1509 breakout defaults to [0:0] (0x3E).
//const byte SX1509_ADDRESS = 0x3E;  // SX1509 I2C address (00)
const byte SX1509_ADDRESS = 0x3F;  // SX1509 I2C address (01)
//const byte SX1509_ADDRESS = 0x70;  // SX1509 I2C address (10)
//const byte SX1509_ADDRESS = 0x71;  // SX1509 I2C address (11)

// Arduino pin definitions
const byte resetPin = 8;
const byte interruptPin = 3;

// SX1509 I/O pin definitions
const byte upPin = 1;
const byte downPin = 5;
int pwmLED = 14;

// Create a new sx1509Class object
sx1509Class sx1509(SX1509_ADDRESS, resetPin, interruptPin);

// global variables
byte intensity = 0;
const byte increment = 1;

void setup()
{
  // Must first initialize the sx1509:
  sx1509.init();

  // Configure the PWM'ing LED. For more info see example 2.
  sx1509.ledDriverInit(pwmLED);
  sx1509.pwm(pwmLED, intensity);

  // Setup the button pins. The upPin will be pulled low, while
  //  the downPin will be pulled high. The upPin button will cause
  //  that pin to go high. The downPin button will cause that pin
  //  to go low.
  sx1509.pinDir(upPin, INPUT);  // Configures the pin as an input
  sx1509.writePin(upPin, LOW);  // Activates pull-down resistor
  // Now we enable the interrupt on upPin. A signal going from 0V
  //  to 3.3V (rising) will mean the button is being pressed.
  //  That's when we want the interrupt to trigger.
  sx1509.enableInterrupt(upPin, RISING);

  sx1509.pinDir(downPin, INPUT);  // Configures the pin as an input
  sx1509.writePin(downPin, HIGH);  // Activates pull-up resistor
  // Now we enable the interrupt on downPin. A signal going from 3.3V
  //  to 0 (falling) will mean the button is being pressed.
  //  That's when we want the interrupt to trigger.
  sx1509.enableInterrupt(downPin, FALLING);

  // Stuff to configure button debouncing:

  // The clock must be configured for debouncing to work:
  // The configClock command takes 4 parameters (all optional).
  // First is whether to use an external clock signal or external.
  //  Internal is easier, requires less connections to SX1509.
  // Next two parameters can be used to configure OSCIO as an
  //  output or input. And sets the output frequency (if config'd
  //  as an output.
  // Last parameter sets the clock divider. This should be a value
  //  between 1 and 7. clkX = fOSC / (2^(thisValue - 1)
  sx1509.configClock(INTERNAL_CLOCK, OUTPUT, 0xE, 1);
  // Sending this command with no parameters is also an option.
  //  This will automatically select the internal oscillator.
  //  Divider of 1 on the clock (so it'll go at 2MHz)
  //  And leave the OSCIO pin unused:
  //sx1509.configClock();

  // the debounceConfig function sets the debounce time. This
  //  function's parameter should be a 3-bit value.
  // 0: 0.5ms * 2MHz/fOSC
  // 1: 1ms * 2MHz/fOSC
  // 2: 2ms * 2MHz/fOSC
  // 3: 4ms * 2MHz/fOSC
  // 4: 8ms * 2MHz/fOSC
  // 5: 16ms * 2MHz/fOSC
  // 6: 32ms * 2MHz/fOSC
  // 7: 64ms * 2MHz/fOSC
  sx1509.debounceConfig(7);  // maximum debuonce time

  // Now we call debounceEnable on the pins we want to debounce:
  sx1509.debounceEnable(upPin);
  sx1509.debounceEnable(downPin);
}

// The loop will demo the interruptSource() function as well
//  as readPin and pwm.
void loop()
{
  // The interrupt pin will go low when an interrupt has occured
  if (digitalRead(interruptPin) == 0)
  {
    // The interruptSource function will return a 16-bit value.
    //   where each bit represents on of the pins. A 1-value
    //   bit means that pin was the source of an interrupt.
    unsigned int interruptSource = sx1509.interruptSource();

    // When need to check a particular bit against the
    //  interruptSource return value. This will check if upPin
    //  created the interrupt:
    if (interruptSource & (1<<upPin))
    {
      // Let's stay here until the upPin is released. upPin is
      //  pulled low, when the button is pressed it goes high.
      //  So do this loop while the upPin remains high.
      while (sx1509.readPin(upPin) == 1)
      {
        // Increment intensity, and output that to the pwm'ing LED
        intensity+=increment;
        sx1509.pwm(pwmLED, intensity);
      }
    }

    // Now we'll check if downPin created the interrupt.
    if (interruptSource & (1<<downPin))
    {
      // If so, do the same thing while this pin reads low.
      while (sx1509.readPin(downPin) == 0)
      {
        // Decrement intensity, and send that new value to the pwm
        intensity-=increment;
        sx1509.pwm(pwmLED, intensity);
      }
    }
  }
}
```

---
