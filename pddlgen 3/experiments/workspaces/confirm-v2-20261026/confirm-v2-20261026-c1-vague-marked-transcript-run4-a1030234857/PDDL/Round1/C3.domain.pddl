(define (domain blocksworld-cranes-c3)
  (:requirements :strips :typing :negative-preconditions)
  (:types block table crane - object)
  (:predicates
    (clear ?x - object)
    (flagged ?x - object)
    (handempty ?c - crane)
    (heavy ?b - block)
    (heavy-capable ?c - crane)
    (marked ?b - block)
    (on ?b1 - block ?b2 - block)
    (ontable ?b - block ?t - table)
    (sealed ?b - block)
    (table-full ?t - table)
    (holding ?c - crane ?b - block)
  )

  (:action pick-up-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (flagged ?t)) (not (heavy ?b)) (not (marked ?b)))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (ontable ?b ?t)) (holding ?c ?b) (not (table-full ?t)))
  )

  (:action pick-up-heavy-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (flagged ?t)) (heavy ?b) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (ontable ?b ?t)) (holding ?c ?b) (not (table-full ?t)))
  )

  (:action pick-up-marked-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (flagged ?t)) (marked ?b) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (ontable ?b ?t)) (holding ?c ?b) (not (table-full ?t)))
  )

  (:action put-down-on-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (flagged ?t)) (not (table-full ?t)))
    :effect (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (holding ?c ?b)))
  )

  (:action stack
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (holding ?c ?b1) (clear ?b2) (not (sealed ?b1)))
    :effect (and (handempty ?c) (clear ?b1) (not (clear ?b2)) (on ?b1 ?b2) (not (holding ?c ?b1)))
  )

  (:action unstack
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (handempty ?c) (clear ?b1) (on ?b1 ?b2) (not (heavy ?b1)) (not (marked ?b1)))
    :effect (and (not (handempty ?c)) (not (clear ?b1)) (clear ?b2) (not (on ?b1 ?b2)) (holding ?c ?b1))
  )

  (:action unstack-heavy
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (handempty ?c) (clear ?b1) (on ?b1 ?b2) (heavy ?b1) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (not (clear ?b1)) (clear ?b2) (not (on ?b1 ?b2)) (holding ?c ?b1))
  )

  (:action unstack-marked
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (handempty ?c) (clear ?b1) (on ?b1 ?b2) (marked ?b1) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (not (clear ?b1)) (clear ?b2) (not (on ?b1 ?b2)) (holding ?c ?b1))
  )
)
