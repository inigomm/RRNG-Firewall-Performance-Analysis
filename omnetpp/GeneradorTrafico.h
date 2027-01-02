//
// Generador de tráfico Poisson parametrizable por flujo (Práctica 4 RRNG)
//

#ifndef __FIREWALLSIM_GENERADORTRAFICO_H_
#define __FIREWALLSIM_GENERADORTRAFICO_H_

#include <omnetpp.h>

using namespace omnetpp;

class GeneradorTrafico : public cSimpleModule
{
  private:
    int flowId = 0;
    int targetRule = 1;
    double meanInterarrival = 0.0;
    cMessage *sendEvent = nullptr;

  public:
    virtual ~GeneradorTrafico();

  protected:
    virtual void initialize() override;
    virtual void handleMessage(cMessage *msg) override;
};

#endif
