(define (domain blocksworld-c4)
  (:requirements :strips :typing :negative-preconditions)
  (:types block table crane - object)
  (:predicates
    (clear ?x - object)
    (flagged ?x - object)
    (handempty ?c - crane)
    (heavy ?b - block)
    (heavy-capable ?c - crane)
    (marked ?b - block)
    (on ?b1 ?b2 - block)
    (ontable ?b - block ?t - table)
    (sealed ?b - block)
    (table-full ?t - table)
    (holding ?c - crane ?b - block)
  )

  (:action pick-up-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (clear ?b) (ontable ?b ?t) (handempty ?c) (not (heavy ?b)))
    :effect (and (not (ontable ?b ?t)) (not (clear ?b)) (not (handempty ?c)) (holding ?c ?b) (not (table-full ?t)))
  )

  (:action pick-up-heavy-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (clear ?b) (ontable ?b ?t) (handempty ?c) (heavy ?b) (heavy-capable ?c))
    :effect (and (not (ontable ?b ?t)) (not (clear ?b)) (not (handempty ?c)) (holding ?c ?b) (not (table-full ?t)))
  )

  (:action put-down-on-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (table-full ?t)))
    :effect (and (not (holding ?c ?b)) (handempty ?c) (clear ?b) (ontable ?b ?t))
  )

  (:action stack
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (holding ?c ?b1) (clear ?b2) (not (marked ?b2)) (not (sealed ?b1)) (not (heavy ?b1)))
    :effect (and (not (holding ?c ?b1)) (handempty ?c) (clear ?b1) (on ?b1 ?b2) (not (clear ?b2)))
  )

  (:action stack-heavy
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (holding ?c ?b1) (clear ?b2) (not (marked ?b2)) (not (sealed ?b1)) (heavy ?b1) (heavy-capable ?c))
    :effect (and (not (holding ?c ?b1)) (handempty ?c) (clear ?b1) (on ?b1 ?b2) (not (clear ?b2)))
  )

  (:action unstack
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (on ?b1 ?b2) (clear ?b1) (handempty ?c) (not (heavy ?b1)))
    :effect (and (holding ?c ?b1) (clear ?b2) (not (clear ?b1)) (not (handempty ?c)) (not (on ?b1 ?b2)))
  )

  (:action unstack-heavy
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (on ?b1 ?b2) (clear ?b1) (handempty ?c) (heavy ?b1) (heavy-capable ?c))
    :effect (and (holding ?c ?b1) (clear ?b2) (not (clear ?b1)) (not (handempty ?c)) (not (on ?b1 ?b2)))
  )
)
