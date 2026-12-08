// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/*
 * UrbanMove Taxi Services - TaxiBooking (CA2 prototype)
 * Author: Shahzaib Hassan (2024669), CCT College Dublin
 *
 * A passenger books a ride and pays the fixed fare into the contract (escrow).
 * A licensed driver accepts the ride and completes it; the fare is then paid
 * to the driver. The passenger can cancel before completion for a full refund.
 *
 * States: Requested -> Accepted -> Completed
 *         Requested / Accepted -> Cancelled (refund)
 */
contract TaxiBooking {
    enum Status { Requested, Accepted, Completed, Cancelled }

    struct Ride {
        address passenger;
        address driver;
        uint256 fare;
        Status  status;
    }

    address public owner;                              // UrbanMove
    uint256 public fare;                               // fixed fare in wei
    uint256 public rideCount;
    mapping(uint256 => Ride) public rides;
    mapping(address => bool) public licensedDriver;    // NTA SPSV licence checked off-chain

    event DriverRegistered(address indexed driver);
    event RideBooked(uint256 indexed id, address indexed passenger, uint256 fare);
    event RideAccepted(uint256 indexed id, address indexed driver);
    event RideCompleted(uint256 indexed id, address indexed driver, uint256 fare);
    event RideCancelled(uint256 indexed id, address indexed passenger, uint256 refund);

    modifier onlyOwner() {
        require(msg.sender == owner, "Only UrbanMove");
        _;
    }

    modifier onlyPassenger(uint256 id) {
        require(msg.sender == rides[id].passenger, "Only the passenger");
        _;
    }

    modifier onlyDriver(uint256 id) {
        require(msg.sender == rides[id].driver, "Only the driver");
        _;
    }

    modifier rideExists(uint256 id) {
        require(id > 0 && id <= rideCount, "Ride does not exist");
        _;
    }

    constructor(uint256 _fare) {
        require(_fare > 0, "Fare must be above zero");
        owner = msg.sender;
        fare = _fare;
    }

    // UrbanMove adds a driver after checking their SPSV licence
    function registerDriver(address _driver) external onlyOwner {
        require(_driver != address(0), "Invalid address");
        licensedDriver[_driver] = true;
        emit DriverRegistered(_driver);
    }

    // Passenger books and pays the exact fare into the contract
    function bookRide() external payable returns (uint256 id) {
        require(msg.value == fare, "Wrong fare");
        id = ++rideCount;
        rides[id] = Ride(msg.sender, address(0), msg.value, Status.Requested);
        emit RideBooked(id, msg.sender, msg.value);
    }

    // Only a licensed driver can accept a requested ride
    function acceptRide(uint256 id) external rideExists(id) {
        require(licensedDriver[msg.sender], "Driver not licensed");
        Ride storage r = rides[id];
        require(r.status == Status.Requested, "Ride not available");
        require(msg.sender != r.passenger, "Cannot drive own ride");
        r.driver = msg.sender;
        r.status = Status.Accepted;
        emit RideAccepted(id, msg.sender);
    }

    // Driver completes the ride; the fare is released to the driver
    function completeRide(uint256 id) external rideExists(id) onlyDriver(id) {
        Ride storage r = rides[id];
        require(r.status == Status.Accepted, "Ride not accepted");
        r.status = Status.Completed;
        (bool ok, ) = payable(r.driver).call{value: r.fare}("");
        require(ok, "Payment failed");
        emit RideCompleted(id, r.driver, r.fare);
    }

    // Passenger cancels before completion and gets the full fare back
    function cancelRide(uint256 id) external rideExists(id) onlyPassenger(id) {
        Ride storage r = rides[id];
        require(
            r.status == Status.Requested || r.status == Status.Accepted,
            "Cannot cancel now"
        );
        r.status = Status.Cancelled;
        (bool ok, ) = payable(r.passenger).call{value: r.fare}("");
        require(ok, "Refund failed");
        emit RideCancelled(id, r.passenger, r.fare);
    }

    // Read-only: ride details
    function getRide(uint256 id)
        external
        view
        rideExists(id)
        returns (address passenger, address driver, uint256 rideFare, Status status)
    {
        Ride storage r = rides[id];
        return (r.passenger, r.driver, r.fare, r.status);
    }

    // Read-only: ETH currently held in escrow
    function escrowBalance() external view returns (uint256) {
        return address(this).balance;
    }
}
