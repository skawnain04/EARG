(define (domain flare-domain-small)

(:requirements :strips :typing)

(:types 
    node
)
(:predicates
    
    (has-compromised-customer-pc)
    (has-compromised-engineering-workstations)
    (has-connected ?at - node ?to - node)
    (plc-offline ?node - node)
    (has-access-to-windows-server ?node - node)
    (has-vulnerability-CVE-2019-0575 ?node - node)
    (has-vulnerability-CVE-2019-0584 ?node - node)
    (has-vulnerability-CVE-2018-0538 ?node - node)
    (has-done-remote-code-execution ?node - node)
    (has-improper-vpn-firewall-configuration ?node - node)
    (has-access-to-network ?node - node)
    (has-vulnerability-CVE-2017-9312 ?node - node)
    (has-exploit-improperly-implemented-fields-in-stack ?node - node)
    (has-access-to-plc-port-1132-tcp ?node - node)
    (has-done-denial-of-service-in-PLC1 ?node - node)
    (has-Allen-Bradley-L30ERMS-safety-devices-v30-and-earlier ?node - node)
    (has-fault-valve-blocked-close-due-to-compromised ?node - node)
    (has-fault-manual-isolation-valve-close-due-to-compromised ?node - node)
    (has-fault-pilot-low-supply-pressure-due-to-compromised ?node - node)
    (has-fault-pilot-extinction-due-to-compromised ?node - node)
    (has-fault-flare-flameout)
    

)

(:action access-to-windows-server
    :parameters (?at - node)
    :precondition (and     (has-compromised-customer-pc)
                           (has-compromised-engineering-workstations)
                           )
    :effect (and
                (has-access-to-windows-server ?at)
    )
)

(:action exploits-vulnerability-CVE-2018-0296
    :parameters (?at ?to - node)
    :precondition (and     (has-improper-vpn-firewall-configuration ?at)
                           (has-connected ?at ?to)
                           )
    :effect (and
                (has-access-to-network ?to)
    )
)

(:action exploits-vulnerability-CVE-2019-0575
    :parameters (?at ?to - node)
    :precondition (and     (has-access-to-windows-server ?at)
                           (has-vulnerability-CVE-2019-0575 ?at)
                           (has-done-remote-code-execution ?at)
                           (has-connected ?at ?to)
                           )
    :effect (and
                (has-access-to-network ?to)
    )
)
(:action exploits-vulnerability-CVE-2019-0584
    :parameters (?at ?to - node)
    :precondition (and    
                          (has-access-to-windows-server ?at)
                          (has-vulnerability-CVE-2019-0584 ?at)
                          (has-done-remote-code-execution ?at)
                          (has-connected ?at ?to)
                          )
    :effect (and
                 (has-access-to-network ?to)
    )
)
(:action exploits-vulnerability-CVE-2018-0538
    :parameters (?at ?to - node)
    :precondition (and    
                          (has-access-to-windows-server ?at)
                          (has-vulnerability-CVE-2018-0538 ?at)
                          (has-done-remote-code-execution ?at)
                          (has-connected ?at ?to)
                          )
    :effect (and
                 (has-access-to-network ?to)
    )
)

(:action exploits-vulnerability-CVE-2017-9312
    :parameters (?at ?to - node)
    :precondition (and 
                        (has-connected ?at ?to)
                        (has-access-to-network ?at)
                        (has-vulnerability-CVE-2017-9312 ?to)
                        )
    :effect (and
                 (has-done-denial-of-service-in-PLC1 ?to)
                 (plc-offline ?to)
                 (has-exploit-improperly-implemented-fields-in-stack ?to)
                 (has-access-to-plc-port-1132-tcp ?to)
                 (has-Allen-Bradley-L30ERMS-safety-devices-v30-and-earlier ?to)
    )
)   

(:action causes-fault-valve-blocked-close-due-to
    :parameters (?to - node)
    :precondition (and 
                 (has-done-denial-of-service-in-PLC1 ?to)
                 (plc-offline ?to)
                 (has-exploit-improperly-implemented-fields-in-stack ?to)
                 (has-access-to-plc-port-1132-tcp ?to)
                 (has-Allen-Bradley-L30ERMS-safety-devices-v30-and-earlier ?to)
    )
    :effect (and
                (has-fault-valve-blocked-close-due-to-compromised ?to)
    )
)

(:action causes-fault-manual-isolation-valve-close-due-to-valve-blocked-close
    :parameters (?to - node)
    :precondition (and 
                    (has-fault-valve-blocked-close-due-to-compromised ?to)
    )
    :effect (and
                (has-fault-manual-isolation-valve-close-due-to-compromised ?to)
    )
)

(:action causes-fault-pilot-low-supply-pressure-due-to-manual-isolation-valve-close
    :parameters (?to - node)
    :precondition (and 
                   (has-fault-manual-isolation-valve-close-due-to-compromised ?to)
    )
    :effect (and
               (has-fault-pilot-low-supply-pressure-due-to-compromised ?to)
    )
)

(:action causes-fault-pilot-extinction-due-to-pilot-low-supply-pressure
    :parameters (?to - node)
    :precondition (and 
                    (has-fault-pilot-low-supply-pressure-due-to-compromised ?to)
    )
    :effect (and
               (has-fault-pilot-extinction-due-to-compromised ?to)
    )
)

;made up action for simplification
(:action causes-fault-flare-flameout
    :parameters (?node1 - node)
    :precondition (and 
                      (has-fault-pilot-extinction-due-to-compromised ?node1)
    )
    :effect (and
              (has-fault-flare-flameout)
    )
)
)