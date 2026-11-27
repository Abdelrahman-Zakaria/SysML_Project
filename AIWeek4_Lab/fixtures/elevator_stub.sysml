package SmartElevatorSystem {
    port def DoorCommandPort;
    part def CabinController {
        port doorCmd : DoorCommandPort;
    }
    action def MoveToFloor;
    requirement def MaxDoorCloseTime;
}