//
// Generador de tráfico Poisson parametrizable por flujo (Práctica 4 RRNG)
//

#include "GeneradorTrafico.h"
#include "FirewallPacket_m.h"

Define_Module(GeneradorTrafico);

GeneradorTrafico::~GeneradorTrafico()
{
    cancelAndDelete(sendEvent);
    sendEvent = nullptr;
}

void GeneradorTrafico::initialize()
{
    flowId = par("flowId").intValue();
    targetRule = par("targetRule").intValue();
    double lambdaKpps = par("lambdaKpps").doubleValue();

    if (targetRule < 0)
        throw cRuntimeError("GeneradorTrafico: targetRule debe ser >= 0 (recibido: %d)", targetRule);

    if (lambdaKpps > 0.0) {
        meanInterarrival = 1.0 / (lambdaKpps * 1000.0); // SI: segundos
        sendEvent = new cMessage("sendPacket");
        scheduleAt(simTime() + exponential(meanInterarrival), sendEvent);
    }
}

void GeneradorTrafico::handleMessage(cMessage *msg)
{
    if (msg == sendEvent) {
        auto *pkt = new FirewallPacket(flowId == 0 ? "pktNormal" : "pktDoS");
        pkt->setFlowId(flowId);
        pkt->setTargetRule(targetRule);
        pkt->setByteLength(64);
        send(pkt, "out");

        scheduleAt(simTime() + exponential(meanInterarrival), sendEvent);
    }
    else {
        delete msg;
    }
}
