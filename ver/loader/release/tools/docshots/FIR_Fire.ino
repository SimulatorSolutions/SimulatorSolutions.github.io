//=======================================================================================================
//  SIMSTACK FIRE DEMO
//  (c) Simulator Solutions 2015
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

