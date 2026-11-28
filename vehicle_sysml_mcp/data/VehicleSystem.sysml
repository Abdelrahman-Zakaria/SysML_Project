
package VehicleSystem {

    part def Car {
        attribute Model_Name : String;
        attribute MaxSpeed : Real;
        attribute numberOfWheels : Integer;
        attribute numberOfDoors : Integer;

        port Supply_IN;
        port getSignal;
    }

    part def Motor {
        attribute Power : Real;
        port supply_out;
    }

    part def Battery {
        attribute voltage : Real;
        attribute capacity : Real;
        attribute isCharging : Boolean;
        port Supply_IN;
    }

    part def Wheel {
        attribute radius : Real;
        attribute pressure : Real;
    }

    part def Controller {
        port giveSignal;
        port getSignal;
    }

    connection BatteryToMotor;
    connection ControllerToMotor;
    connection ControllerToWheels;

    action def StartCar;
    action def checkBattery;
}
