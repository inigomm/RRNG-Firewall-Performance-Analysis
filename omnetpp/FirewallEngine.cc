//
// Motor unificado de cortafuegos: cola FIFO (K-1) + CPU exclusiva ([DEC-02], [DEC-03])
//

#include "FirewallEngine.h"
#include <cstdio>

Define_Module(FirewallEngine);

FirewallEngine::~FirewallEngine()
{
    cancelAndDelete(serviceEndEvent);
    serviceEndEvent = nullptr;

    delete currentPacket;
    currentPacket = nullptr;

    while (!queue.isEmpty()) {
        delete queue.pop();
    }
}

void FirewallEngine::initialize()
{
    K = par("K").intValue();
    if (K < 1)
        throw cRuntimeError("FirewallEngine: K debe ser >= 1 (recibido: %d)", K);

    queueCapacity = K - 1;
    meanKernelTime = par("meanKernelTime").doubleValue();
    meanRuleTime = par("meanRuleTime").doubleValue();
    useErlangOptimization = par("useErlangOptimization").boolValue();

    if (meanKernelTime <= 0.0 || meanRuleTime <= 0.0)
        throw cRuntimeError("FirewallEngine: meanKernelTime y meanRuleTime deben ser > 0");

    queue.setName("dmaRxQueue");
    serviceEndEvent = new cMessage("serviceEnd");
    currentPacket = nullptr;
    busy = false;
    remainingRules = 0;
    droppedCount = 0;

    dropRateSignal = registerSignal("dropRate");
    cpuUtilSignal = registerSignal("cpuUtil");
    systemOccupancySignal = registerSignal("systemOccupancy");

    // Estado inicial en t = 0 para integración exacta de timeavg tras warmup-period
    emit(cpuUtilSignal, 0L);
    emit(systemOccupancySignal, 0L);

    WATCH(queue);
    WATCH(busy);
    WATCH(droppedCount);
}

void FirewallEngine::emitOccupancy()
{
    long occ = static_cast<long>(queue.getLength()) + (busy ? 1L : 0L);
    emit(systemOccupancySignal, occ);
}

void FirewallEngine::startService(FirewallPacket *pkt)
{
    currentPacket = pkt;
    busy = true;

    int M = pkt->getTargetRule();

    emit(cpuUtilSignal, 1L);

    if (useErlangOptimization) {
        double serviceTime = exponential(meanKernelTime);
        if (M > 0)
            serviceTime += gamma_d(static_cast<double>(M), meanRuleTime);
        remainingRules = 0;
        scheduleAt(simTime() + serviceTime, serviceEndEvent);
    }
    else {
        // Modo bucle secuencial (exclusivamente para Test T4): 1 etapa kernel + M etapas de regla
        remainingRules = M;
        scheduleAt(simTime() + exponential(meanKernelTime), serviceEndEvent);
    }
}

void FirewallEngine::handleMessage(cMessage *msg)
{
    if (msg == serviceEndEvent) {
        // En modo bucle (T4), recorrer las M etapas exponenciales de evaluación de reglas
        if (remainingRules > 0) {
            --remainingRules;
            scheduleAt(simTime() + exponential(meanRuleTime), serviceEndEvent);
            return;
        }

        // Paquete completado: enviar al sumidero
        FirewallPacket *finishedPkt = currentPacket;
        currentPacket = nullptr;
        send(finishedPkt, "out");

        if (!queue.isEmpty()) {
            auto *nextPkt = check_and_cast<FirewallPacket *>(queue.pop());
            startService(nextPkt);
            emitOccupancy();
        }
        else {
            busy = false;
            emit(cpuUtilSignal, 0L);
            emitOccupancy();
        }
    }
    else {
        auto *pkt = check_and_cast<FirewallPacket *>(msg);

        if (!busy) {
            emit(dropRateSignal, 0L);
            startService(pkt);
            emitOccupancy();
        }
        else if (queue.getLength() < queueCapacity) {
            emit(dropRateSignal, 0L);
            queue.insert(pkt);
            emitOccupancy();
        }
        else {
            ++droppedCount;
            emit(dropRateSignal, 1L);
            delete pkt;
        }
    }
}

void FirewallEngine::refreshDisplay() const
{
    char buf[64];
    std::snprintf(buf, sizeof(buf), "Cola: %d | CPU: %s | Drops: %ld",
                  queue.getLength(), busy ? "ON" : "OFF", droppedCount);
    getDisplayString().setTagArg("t", 0, buf);
}
