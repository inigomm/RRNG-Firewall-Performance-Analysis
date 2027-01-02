//
// Sumidero de paquetes procesados: mide retardo W y caudal efectivo (Práctica 4 RRNG)
//

#ifndef __FIREWALLSIM_SUMIDEROMETRICAS_H_
#define __FIREWALLSIM_SUMIDEROMETRICAS_H_

#include <omnetpp.h>

using namespace omnetpp;

class SumideroMetricas : public cSimpleModule
{
  private:
    simsignal_t endToEndDelaySignal = SIMSIGNAL_NULL;
    simsignal_t normalPacketsSignal = SIMSIGNAL_NULL;

    // Contadores exclusivamente visuales para Qtenv (nunca exportados con recordScalar)
    long receivedCount = 0;
    double sumDelay = 0.0;

  protected:
    virtual void initialize() override;
    virtual void handleMessage(cMessage *msg) override;
    virtual void refreshDisplay() const override;
    virtual void finish() override;
};

#endif
