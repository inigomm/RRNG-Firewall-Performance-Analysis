//
// Sumidero de paquetes procesados: mide retardo W y caudal efectivo (Práctica 4 RRNG)
//

#include "SumideroMetricas.h"
#include "FirewallPacket_m.h"
#include <algorithm>
#include <cstdio>

Define_Module(SumideroMetricas);

void SumideroMetricas::initialize()
{
    endToEndDelaySignal = registerSignal("endToEndDelay");
    normalPacketsSignal = registerSignal("normalPackets");
    receivedCount = 0;
    sumDelay = 0.0;

    WATCH(receivedCount);
}

void SumideroMetricas::handleMessage(cMessage *msg)
{
    auto *pkt = check_and_cast<FirewallPacket *>(msg);
    simtime_t w = simTime() - pkt->getCreationTime();

    emit(endToEndDelaySignal, w);
    if (pkt->getFlowId() == 0)
        emit(normalPacketsSignal, 1L);

    ++receivedCount;
    sumDelay += w.dbl();

    delete pkt;
}

void SumideroMetricas::refreshDisplay() const
{
    double avgMs = (receivedCount > 0) ? (sumDelay / static_cast<double>(receivedCount)) * 1e3 : 0.0;
    char buf[64];
    std::snprintf(buf, sizeof(buf), "Recibidos: %ld | E[W]: %.3f ms", receivedCount, avgMs);
    getDisplayString().setTagArg("t", 0, buf);
}

void SumideroMetricas::finish()
{
    simtime_t warmup = getSimulation()->getWarmupPeriod();
    double measDur = std::max(0.0, (simTime() - warmup).dbl());
    recordScalar("measurementDuration", measDur);
}
