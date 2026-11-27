package VehicleSystem {
    part def Engine {
        attribute mass : Real;
    }
    part def Vehicle {
        part engine : Engine;
    }
}