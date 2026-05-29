package main

import (
	"bufio"
	"encoding/json"
	"fmt"
	"log"
	"math/rand"
	"os"
	"os/signal"
	"sync"
	"syscall"
	"time"
)

// Packet represents a simulated network packet
type Packet struct {
	SrcIP          string    `json:"src_ip"`
	DstIP          string    `json:"dst_ip"`
	Protocol       string    `json:"protocol"`
	PacketSize     int       `json:"packet_size"`
	Timestamp      time.Time `json:"timestamp"`
	ResponseTimeMs float64   `json:"response_time_ms"`
	Flags          string    `json:"flags"`
	Status         string    `json:"status"`
}

// Stats tracks collector statistics
type Stats struct {
	mu             sync.Mutex
	totalPackets   int
	packetsByProto map[string]int
}

func (s *Stats) increment(protocol string) {
	s.mu.Lock()
	defer s.mu.Unlock()
	s.totalPackets++
	s.packetsByProto[protocol]++
}

func (s *Stats) print() {
	s.mu.Lock()
	defer s.mu.Unlock()
	fmt.Printf("\n=== СТАТИСТИКА СБОРЩИКА ===\n")
	fmt.Printf("Всего собрано пакетов: %d\n", s.totalPackets)
	fmt.Println("По протоколам:")
	for proto, count := range s.packetsByProto {
		fmt.Printf("  %s: %d\n", proto, count)
	}
}

var (
	srcIPs = []string{
		"192.168.1.10", "192.168.1.20", "10.0.0.5", "10.0.0.15",
		"172.16.0.1", "172.16.0.2", "192.168.2.100", "10.0.1.50",
	}
	dstIPs = []string{
		"93.184.216.34", "185.199.108.153", "140.82.121.3",
		"142.250.185.78", "216.58.210.174", "151.101.1.140",
	}
	protocols = []string{"TCP", "UDP", "HTTP", "DNS", "HTTPS"}
	flagsMap  = map[string][]string{
		"TCP":   {"SYN", "SYN-ACK", "ACK", "FIN", "RST"},
		"UDP":   {"-"},
		"HTTP":  {"GET", "POST", "200 OK", "404 Not Found", "500 Error"},
		"DNS":   {"QUERY", "RESPONSE"},
		"HTTPS": {"TLS_HELLO", "TLS_HANDSHAKE", "ENCRYPTED"},
	}
	statuses = []string{"ALLOW", "ALLOW", "ALLOW", "BLOCK", "ALLOW"}
)

func randomIP(ips []string) string {
	return ips[rand.Intn(len(ips))]
}

func randomProtocol() string {
	return protocols[rand.Intn(len(protocols))]
}

func randomFlags(protocol string) string {
	flags, ok := flagsMap[protocol]
	if !ok {
		return "-"
	}
	return flags[rand.Intn(len(flags))]
}

func generatePacket() Packet {
	proto := randomProtocol()
	pkt := Packet{
		SrcIP:          randomIP(srcIPs),
		DstIP:          randomIP(dstIPs),
		Protocol:       proto,
		PacketSize:     40 + rand.Intn(1460),
		Timestamp:      time.Now(),
		ResponseTimeMs: 0.5 + rand.Float64()*200,
		Flags:          randomFlags(proto),
		Status:         statuses[rand.Intn(len(statuses))],
	}
	return pkt
}

func generateTraffic(interval time.Duration, packetChan chan<- Packet, stats *Stats, wg *sync.WaitGroup, done <-chan struct{}) {
	defer wg.Done()
	for {
		select {
		case <-done:
			return
		default:
			pkt := generatePacket()
			stats.increment(pkt.Protocol)
			packetChan <- pkt
			time.Sleep(interval + time.Duration(rand.Intn(50))*time.Millisecond)
		}
	}
}

func writeBatch(batch []Packet, file *os.File, batchNum int) error {
	writer := bufio.NewWriter(file)
	for _, pkt := range batch {
		data, err := json.Marshal(pkt)
		if err != nil {
			return fmt.Errorf("marshal error: %w", err)
		}
		if _, err := writer.Write(data); err != nil {
			return fmt.Errorf("write error: %w", err)
		}
		if _, err := writer.Write([]byte("\n")); err != nil {
			return fmt.Errorf("write newline error: %w", err)
		}
	}
	if err := writer.Flush(); err != nil {
		return fmt.Errorf("flush error: %w", err)
	}
	log.Printf("[INFO] Записан батч #%d: %d пакетов", batchNum, len(batch))
	return nil
}

func main() {
	log.SetFlags(log.Ldate | log.Ltime | log.Lshortfile)
	log.Println("[INFO] Запуск сборщика сетевого трафика (Вариант 17)")

	// Конфигурация
	batchSize := 10
	flushInterval := 5 * time.Second
	collectInterval := 200 * time.Millisecond
	outputFile := "../data/network_traffic.json"

	stats := &Stats{
		packetsByProto: make(map[string]int),
	}

	// Канал с буфером (Task 2: буферизация)
	packetChan := make(chan Packet, 100)

	// Канал для graceful shutdown (Task 3)
	done := make(chan struct{})
	sigChan := make(chan os.Signal, 1)
	signal.Notify(sigChan, syscall.SIGINT, syscall.SIGTERM)

	// Запуск генераторов трафика (Task 1: горутины)
	var collectorWg sync.WaitGroup
	numGenerators := 3
	for i := 0; i < numGenerators; i++ {
		collectorWg.Add(1)
		go generateTraffic(collectInterval, packetChan, stats, &collectorWg, done)
	}

	// Открываем файл для записи
	file, err := os.Create(outputFile)
	if err != nil {
		log.Fatalf("[ERROR] Не удалось создать файл: %v", err)
	}
	defer file.Close()
	log.Printf("[INFO] Файл для записи: %s", outputFile)

	// Пакетная запись (Task 2)
	var batch []Packet
	batchNum := 0
	flushTicker := time.NewTicker(flushInterval)
	shutdownComplete := make(chan struct{})

	go func() {
		for {
			select {
			case pkt := <-packetChan:
				batch = append(batch, pkt)
				if len(batch) >= batchSize {
					batchNum++
					if err := writeBatch(batch, file, batchNum); err != nil {
						log.Printf("[ERROR] Ошибка записи батча: %v", err)
					}
					batch = nil
				}

			case <-flushTicker.C:
				if len(batch) > 0 {
					batchNum++
					if err := writeBatch(batch, file, batchNum); err != nil {
						log.Printf("[ERROR] Ошибка записи батча: %v", err)
					}
					batch = nil
				}

			case <-done:
				// Финальный сброс буфера (Task 3: graceful shutdown)
				if len(batch) > 0 {
					batchNum++
					if err := writeBatch(batch, file, batchNum); err != nil {
						log.Printf("[ERROR] Ошибка записи батча: %v", err)
					}
					batch = nil
				}
				flushTicker.Stop()
				close(shutdownComplete)
				return
			}
		}
	}()

	// Ожидание сигнала завершения
	sig := <-sigChan
	log.Printf("[INFO] Получен сигнал: %v. Начинаю graceful shutdown...", sig)
	close(done)

	// Ожидаем завершения генераторов
	collectorWg.Wait()
	log.Println("[INFO] Все генераторы остановлены")

	// Ожидаем финальной записи
	<-shutdownComplete
	log.Println("[INFO] Буфер сброшен")

	// Статистика
	stats.print()
	log.Println("[INFO] Сборщик завершил работу")
}
