//
// Motor unificado de cortafuegos: cola FIFO (K-1) + CPU exclusiva ([DEC-02], [DEC-03])
//

#ifndef __FIREWALLSIM_FIREWALLENGINE_H_
#define __FIREWALLSIM_FIREWALLENGINE_H_

#include <omnetpp.h>
#include "FirewallPacket_m.h"

using namespace omnetpp;

class FirewallEngine : public cSimpleModule
{
  private:
    int K = 512;
    int queueCapacity = 511;
    double meanKernelTime = 2.65e-6;
    double meanRuleTime = 0.05e-6;
    bool useErlangOptimization = true;

    cQueue queue;
    FirewallPacket *currentPacket = nullptr;
    cMessage *serviceEndEvent = nullptr;
    bool busy = false;
    int remainingRules = 0;

    // Contador exclusivamente visual para Qtenv (nunca exportado con recordScalar)
    long droppedCount = 0;

    simsignal_t dropRateSignal = SIMSIGNAL_NULL;
    simsignal_t cpuUtilSignal = SIMSIGNAL_NULL;
    simsignal_t systemOccupancySignal = SIMSIGNAL_NULL;

    void startService(FirewallPacket *pkt);
    void emitOccupancy();

  public:
    virtual ~FirewallEngine();

  protected:
    virtual void initialize() override;
    virtual void handleMessage(cMessage *msg) override;
    virtual void refreshDisplay() const override;
};

#endif
