package n1test

// 채널 반복: 기준1은 O, 2단계에서 기준4 X(채널에서 하나씩 받는 반복)로 뺀다.
func Worker(jobs <-chan int) {
	for id := range jobs {
		_ = getName(id) // want read d=1 channel // crit c2=dep src=chan c4=channel x=c4:channel
	}
}

func SelectWorker(jobs <-chan int, done <-chan struct{}) {
	for {
		select {
		case id := <-jobs:
			_ = getName(id) // want read d=1 for-chan-recv // crit c2=dep src=chan c4=channel x=c4:channel
		case <-done:
			return
		}
	}
}
