package main

import (
	"encoding/json"
	"os"
	"sync"
	"testing"
	"time"
)

func TestGeneratePacket(t *testing.T) {
	pkt := generatePacket()

	if pkt.SrcIP == "" {
		t.Error("SrcIP should not be empty")
	}
	if pkt.DstIP == "" {
		t.Error("DstIP should not be empty")
	}
	if pkt.Protocol == "" {
		t.Error("Protocol should not be empty")
	}
	if pkt.PacketSize < 40 || pkt.PacketSize > 1500 {
		t.Errorf("PacketSize out of range: %d", pkt.PacketSize)
	}
	if pkt.ResponseTimeMs < 0 || pkt.ResponseTimeMs > 300 {
		t.Errorf("ResponseTimeMs out of range: %f", pkt.ResponseTimeMs)
	}
	if pkt.Flags == "" {
		t.Error("Flags should not be empty")
	}
	if pkt.Status == "" {
		t.Error("Status should not be empty")
	}
}

func TestPacketJSONMarshaling(t *testing.T) {
	pkt := generatePacket()
	data, err := json.Marshal(pkt)
	if err != nil {
		t.Fatalf("Failed to marshal packet: %v", err)
	}

	var decoded Packet
	if err := json.Unmarshal(data, &decoded); err != nil {
		t.Fatalf("Failed to unmarshal packet: %v", err)
	}

	if decoded.SrcIP != pkt.SrcIP {
		t.Errorf("SrcIP mismatch: got %s, want %s", decoded.SrcIP, pkt.SrcIP)
	}
}

func TestStats(t *testing.T) {
	stats := &Stats{
		packetsByProto: make(map[string]int),
	}

	stats.increment("TCP")
	stats.increment("TCP")
	stats.increment("UDP")

	if stats.totalPackets != 3 {
		t.Errorf("Expected totalPackets=3, got %d", stats.totalPackets)
	}
	if stats.packetsByProto["TCP"] != 2 {
		t.Errorf("Expected TCP count=2, got %d", stats.packetsByProto["TCP"])
	}
	if stats.packetsByProto["UDP"] != 1 {
		t.Errorf("Expected UDP count=1, got %d", stats.packetsByProto["UDP"])
	}
}

func TestGenerateTrafficStopOnDone(t *testing.T) {
	packetChan := make(chan Packet, 100)
	stats := &Stats{
		packetsByProto: make(map[string]int),
	}
	var wg sync.WaitGroup
	done := make(chan struct{})

	wg.Add(1)
	go generateTraffic(10*time.Millisecond, packetChan, stats, &wg, done)

	// Let it generate a few packets
	time.Sleep(50 * time.Millisecond)
	close(done)
	wg.Wait()

	if stats.totalPackets == 0 {
		t.Error("Expected at least 1 packet to be generated")
	}
}

func TestWriteBatchToFile(t *testing.T) {
	tmpFile, err := os.CreateTemp("", "test_batch_*.json")
	if err != nil {
		t.Fatalf("Failed to create temp file: %v", err)
	}
	defer os.Remove(tmpFile.Name())

	batch := []Packet{
		{SrcIP: "10.0.0.1", DstIP: "93.184.216.34", Protocol: "TCP", PacketSize: 100, Timestamp: time.Now(), ResponseTimeMs: 10.5, Flags: "SYN", Status: "ALLOW"},
		{SrcIP: "10.0.0.2", DstIP: "185.199.108.153", Protocol: "UDP", PacketSize: 200, Timestamp: time.Now(), ResponseTimeMs: 20.3, Flags: "-", Status: "ALLOW"},
	}

	if err := writeBatch(batch, tmpFile, 1); err != nil {
		t.Fatalf("writeBatch failed: %v", err)
	}

	// Verify file content
	content, err := os.ReadFile(tmpFile.Name())
	if err != nil {
		t.Fatalf("Failed to read temp file: %v", err)
	}

	lines := 0
	for _, b := range content {
		if b == '\n' {
			lines++
		}
	}
	if lines != 2 {
		t.Errorf("Expected 2 lines in file, got %d", lines)
	}
}

func TestRandomIP(t *testing.T) {
	ips := []string{"10.0.0.1", "10.0.0.2", "10.0.0.3"}
	ip := randomIP(ips)
	found := false
	for _, v := range ips {
		if v == ip {
			found = true
			break
		}
	}
	if !found {
		t.Errorf("randomIP returned unexpected IP: %s", ip)
	}
}

func TestRandomProtocol(t *testing.T) {
	proto := randomProtocol()
	valid := false
	for _, v := range protocols {
		if v == proto {
			valid = true
			break
		}
	}
	if !valid {
		t.Errorf("randomProtocol returned unexpected protocol: %s", proto)
	}
}

func TestRandomFlags(t *testing.T) {
	flag := randomFlags("TCP")
	if flag != "SYN" && flag != "SYN-ACK" && flag != "ACK" && flag != "FIN" && flag != "RST" {
		t.Errorf("Unexpected TCP flag: %s", flag)
	}

	flag = randomFlags("UDP")
	if flag != "-" {
		t.Errorf("Expected UDP flag '-', got %s", flag)
	}
}
