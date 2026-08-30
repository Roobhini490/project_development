from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from database import get_connection, create_tables


app = FastAPI(
    title="Farmora Logistics Management",
    version="1.0"
)

create_tables()


class PickupRequest(BaseModel):
    farmer_id: str
    crop: str
    quantity: float = Field(gt=0)
    pickup_location: str
    delivery_destination: str


class VehicleAssignment(BaseModel):
    vehicle_number: str
    driver_name: str
    driver_phone: str


@app.get("/")
def home():
    return {
        "project": "Farmora",
        "feature": "Logistics Management",
        "status": "Running"
    }


@app.post("/pickup-request")
def create_pickup_request(data: PickupRequest):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        INSERT INTO logistics (
            farmer_id,
            crop,
            quantity,
            pickup_location,
            delivery_destination,
            status
        )
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            data.farmer_id,
            data.crop,
            data.quantity,
            data.pickup_location,
            data.delivery_destination,
            "Pickup Requested"
        )
    )

    connection.commit()
    pickup_id = cursor.lastrowid
    connection.close()

    return {
        "message": "Pickup request created successfully",
        "pickup_id": pickup_id,
        "status": "Pickup Requested"
    }


@app.get("/pickups")
def get_all_pickups():

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT *
        FROM logistics
        ORDER BY pickup_id DESC
        """
    )

    pickups = cursor.fetchall()
    connection.close()

    return {
        "total_requests": len(pickups),
        "pickups": [dict(pickup) for pickup in pickups]
    }


@app.get("/pickup/{pickup_id}")
def get_pickup(pickup_id: int):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT *
        FROM logistics
        WHERE pickup_id = ?
        """,
        (pickup_id,)
    )

    pickup = cursor.fetchone()
    connection.close()

    if pickup is None:
        raise HTTPException(
            status_code=404,
            detail="Pickup request not found"
        )

    return dict(pickup)


@app.put("/assign-vehicle/{pickup_id}")
def assign_vehicle(
    pickup_id: int,
    data: VehicleAssignment
):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT pickup_id
        FROM logistics
        WHERE pickup_id = ?
        """,
        (pickup_id,)
    )

    pickup = cursor.fetchone()

    if pickup is None:
        connection.close()

        raise HTTPException(
            status_code=404,
            detail="Pickup request not found"
        )

    cursor.execute(
        """
        UPDATE logistics
        SET
            vehicle_number = ?,
            driver_name = ?,
            driver_phone = ?,
            status = ?
        WHERE pickup_id = ?
        """,
        (
            data.vehicle_number,
            data.driver_name,
            data.driver_phone,
            "Vehicle Assigned",
            pickup_id
        )
    )

    connection.commit()
    connection.close()

    return {
        "message": "Vehicle assigned successfully",
        "pickup_id": pickup_id,
        "status": "Vehicle Assigned"
    }


@app.put("/confirm-pickup/{pickup_id}")
def confirm_pickup(pickup_id: int):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT *
        FROM logistics
        WHERE pickup_id = ?
        """,
        (pickup_id,)
    )

    pickup = cursor.fetchone()

    if pickup is None:
        connection.close()

        raise HTTPException(
            status_code=404,
            detail="Pickup request not found"
        )

    if pickup["vehicle_number"] is None:
        connection.close()

        raise HTTPException(
            status_code=400,
            detail="Assign a vehicle before confirming pickup"
        )

    cursor.execute(
        """
        UPDATE logistics
        SET
            pickup_confirmed = 1,
            status = ?
        WHERE pickup_id = ?
        """,
        (
            "In Transit",
            pickup_id
        )
    )

    connection.commit()
    connection.close()

    return {
        "message": "Pickup confirmed. Vehicle is now in transit.",
        "pickup_id": pickup_id,
        "status": "In Transit"
    }


@app.put("/delivered/{pickup_id}")
def mark_delivered(pickup_id: int):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT *
        FROM logistics
        WHERE pickup_id = ?
        """,
        (pickup_id,)
    )

    pickup = cursor.fetchone()

    if pickup is None:
        connection.close()

        raise HTTPException(
            status_code=404,
            detail="Pickup request not found"
        )

    if pickup["pickup_confirmed"] == 0:
        connection.close()

        raise HTTPException(
            status_code=400,
            detail="Pickup must be confirmed first"
        )

    cursor.execute(
        """
        UPDATE logistics
        SET status = ?
        WHERE pickup_id = ?
        """,
        (
            "Delivered",
            pickup_id
        )
    )

    connection.commit()
    connection.close()

    return {
        "message": "Goods delivered successfully",
        "pickup_id": pickup_id,
        "status": "Delivered"
    }


@app.put("/confirm-delivery/{pickup_id}")
def confirm_delivery(pickup_id: int):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT *
        FROM logistics
        WHERE pickup_id = ?
        """,
        (pickup_id,)
    )

    pickup = cursor.fetchone()

    if pickup is None:
        connection.close()

        raise HTTPException(
            status_code=404,
            detail="Pickup request not found"
        )

    if pickup["status"] != "Delivered":
        connection.close()

        raise HTTPException(
            status_code=400,
            detail="Goods must be delivered before confirmation"
        )

    cursor.execute(
        """
        UPDATE logistics
        SET
            delivery_confirmed = 1,
            status = ?
        WHERE pickup_id = ?
        """,
        (
            "Delivery Confirmed",
            pickup_id
        )
    )

    connection.commit()
    connection.close()

    return {
        "message": "Delivery confirmed successfully",
        "pickup_id": pickup_id,
        "status": "Delivery Confirmed"
    }


@app.get("/track/{pickup_id}")
def track_delivery(pickup_id: int):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT *
        FROM logistics
        WHERE pickup_id = ?
        """,
        (pickup_id,)
    )

    pickup = cursor.fetchone()
    connection.close()

    if pickup is None:
        raise HTTPException(
            status_code=404,
            detail="Pickup request not found"
        )

    return {
        "pickup_id": pickup["pickup_id"],
        "farmer_id": pickup["farmer_id"],
        "crop": pickup["crop"],
        "quantity": pickup["quantity"],
        "pickup_location": pickup["pickup_location"],
        "delivery_destination": pickup["delivery_destination"],
        "vehicle_number": pickup["vehicle_number"],
        "driver_name": pickup["driver_name"],
        "driver_phone": pickup["driver_phone"],
        "status": pickup["status"],
        "pickup_confirmed": bool(pickup["pickup_confirmed"]),
        "delivery_confirmed": bool(pickup["delivery_confirmed"])
    }
