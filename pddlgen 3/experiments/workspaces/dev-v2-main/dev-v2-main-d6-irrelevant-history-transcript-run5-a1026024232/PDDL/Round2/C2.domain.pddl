(define (domain blocksworld-cranes-c2)
  (:requirements :strips :typing :negative-preconditions)
  (:types crane block table - object)
  (:predicates
    (clear ?x - object)
    (flagged ?x - object)
    (handempty ?x - object)
    (heavy ?x - object)
    (heavy-capable ?x - object)
    (marked ?x - object)
    (on ?x1 - object ?x2 - object)
    (ontable ?x1 - object ?x2 - object)
    (sealed ?x - object)
    (table-full ?x - object)
  )

  (:action pickup-table-light
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (heavy ?b)) (not (flagged ?t)))
    :effect (and (not (handempty ?c)) (on ?b ?c) (not (ontable ?b ?t)) (not (clear ?b)) (not (table-full ?t)))
  )

  (:action pickup-table-heavy
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (heavy ?b) (heavy-capable ?c) (not (flagged ?t)))
    :effect (and (not (handempty ?c)) (on ?b ?c) (not (ontable ?b ?t)) (not (clear ?b)) (not (table-full ?t)))
  )

  (:action unstack-light
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (handempty ?c) (clear ?b) (on ?b ?under) (not (heavy ?b)) (not (flagged ?under)))
    :effect (and (not (handempty ?c)) (on ?b ?c) (not (on ?b ?under)) (not (clear ?b)) (clear ?under))
  )

  (:action unstack-heavy
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (handempty ?c) (clear ?b) (on ?b ?under) (heavy ?b) (heavy-capable ?c) (not (flagged ?under)))
    :effect (and (not (handempty ?c)) (on ?b ?c) (not (on ?b ?under)) (not (clear ?b)) (clear ?under))
  )

  (:action putdown
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (on ?b ?c) (not (flagged ?t)) (not (table-full ?t)))
    :effect (and (handempty ?c) (not (on ?b ?c)) (ontable ?b ?t) (clear ?b))
  )

  (:action stack
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (on ?b ?c) (clear ?under) (not (marked ?under)) (not (sealed ?b)) (not (flagged ?under)))
    :effect (and (handempty ?c) (not (on ?b ?c)) (on ?b ?under) (clear ?b) (not (clear ?under)))
  )
)
