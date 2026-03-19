<?php
// api/events.php - Calendar events API endpoints

header('Content-Type: application/json');
header('Access-Control-Allow-Origin: *');
header('Access-Control-Allow-Methods: GET, POST, PUT, DELETE');
header('Access-Control-Allow-Headers: Content-Type');

require_once 'config.php';

$db = new Database();
$conn = $db->getConnection();
$method = $_SERVER['REQUEST_METHOD'];

if ($method === 'GET') {
    handleGetEvents($conn);
} elseif ($method === 'POST') {
    handlePostEvent($conn);
} elseif ($method === 'PUT') {
    handlePutEvent($conn);
} elseif ($method === 'DELETE') {
    handleDeleteEvent($conn);
} else {
    http_response_code(405);
    echo json_encode(['error' => 'Method not allowed']);
}

function handleGetEvents($conn) {
    $date = $_GET['date'] ?? null;
    
    if ($date) {
        // Get events for a specific date
        $stmt = $conn->prepare("SELECT id, date, event_type, label, text FROM calendar_events WHERE date = ?");
        $stmt->bind_param("s", $date);
    } else {
        // Get all events
        $stmt = $conn->prepare("SELECT id, date, event_type, label, text FROM calendar_events ORDER BY date");
    }
    
    $stmt->execute();
    $result = $stmt->get_result();
    $events = [];
    
    while ($row = $result->fetch_assoc()) {
        $events[] = $row;
    }
    
    http_response_code(200);
    echo json_encode(['success' => true, 'data' => $events]);
    $stmt->close();
}

function handlePostEvent($conn) {
    $input = json_decode(file_get_contents('php://input'), true);
    
    if (!isset($input['date']) || !isset($input['event_type']) || !isset($input['label']) || !isset($input['text'])) {
        http_response_code(400);
        echo json_encode(['error' => 'Missing required fields']);
        return;
    }
    
    $stmt = $conn->prepare("INSERT INTO calendar_events (date, event_type, label, text) VALUES (?, ?, ?, ?)");
    $stmt->bind_param("ssss", $input['date'], $input['event_type'], $input['label'], $input['text']);
    
    if ($stmt->execute()) {
        http_response_code(201);
        echo json_encode(['success' => true, 'id' => $stmt->insert_id]);
    } else {
        http_response_code(500);
        echo json_encode(['error' => 'Failed to create event']);
    }
    
    $stmt->close();
}

function handlePutEvent($conn) {
    $input = json_decode(file_get_contents('php://input'), true);
    
    if (!isset($input['id']) || !isset($input['date']) || !isset($input['event_type']) || !isset($input['label']) || !isset($input['text'])) {
        http_response_code(400);
        echo json_encode(['error' => 'Missing required fields']);
        return;
    }
    
    $stmt = $conn->prepare("UPDATE calendar_events SET date = ?, event_type = ?, label = ?, text = ? WHERE id = ?");
    $stmt->bind_param("ssssi", $input['date'], $input['event_type'], $input['label'], $input['text'], $input['id']);
    
    if ($stmt->execute()) {
        http_response_code(200);
        echo json_encode(['success' => true]);
    } else {
        http_response_code(500);
        echo json_encode(['error' => 'Failed to update event']);
    }
    
    $stmt->close();
}

function handleDeleteEvent($conn) {
    $input = json_decode(file_get_contents('php://input'), true);
    
    if (!isset($input['id'])) {
        http_response_code(400);
        echo json_encode(['error' => 'Missing event id']);
        return;
    }
    
    $stmt = $conn->prepare("DELETE FROM calendar_events WHERE id = ?");
    $stmt->bind_param("i", $input['id']);
    
    if ($stmt->execute()) {
        http_response_code(200);
        echo json_encode(['success' => true]);
    } else {
        http_response_code(500);
        echo json_encode(['error' => 'Failed to delete event']);
    }
    
    $stmt->close();
}
?>
