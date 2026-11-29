(define (domain crane-blocks-c5)
  (:requirements :strips :typing :negative-preconditions)
  (:types crane block table - object)
  (:predicates
    (clear ?b - block)
    (flagged ?t - table)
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

  (:action pickup-light-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (flagged ?t)) (not (heavy ?b)))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (ontable ?b ?t)) (holding ?c ?b) (not (table-full ?t)))
  )

  (:action pickup-heavy-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (flagged ?t)) (heavy ?b) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (ontable ?b ?t)) (holding ?c ?b) (not (table-full ?t)))
  )

  (:action putdown-on-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (flagged ?t)) (not (table-full ?t)))
    :effect (and (handempty ?c) (clear ?b) (ontable ?b ?t) (table-full ?t) (not (holding ?c ?b)))
  )

  (:action stack-light-on-light
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (holding ?c ?b1) (not (heavy ?b1)) (clear ?b2) (not (heavy ?b2)) (not (sealed ?b1)) (not (marked ?b2)))
    :effect (and (handempty ?c) (clear ?b1) (not (clear ?b2)) (on ?b1 ?b2) (not (holding ?c ?b1)))
  )

  (:action stack-light-on-heavy
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (holding ?c ?b1) (not (heavy ?b1)) (clear ?b2) (heavy ?b2) (heavy-capable ?c) (not (sealed ?b1)) (not (marked ?b2)))
    :effect (and (handempty ?c) (clear ?b1) (not (clear ?b2)) (on ?b1 ?b2) (not (holding ?c ?b1)))
  )

  (:action stack-heavy-on-light
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (holding ?c ?b1) (heavy ?b1) (heavy-capable ?c) (clear ?b2) (not (heavy ?b2)) (not (sealed ?b1)) (not (marked ?b2)))
    :effect (and (handempty ?c) (clear ?b1) (not (clear ?b2)) (on ?b1 ?b2) (not (holding ?c ?b1)))
  )

  (:action stack-heavy-on-heavy
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (holding ?c ?b1) (heavy ?b1) (clear ?b2) (heavy ?b2) (heavy-capable ?c) (not (sealed ?b1)) (not (marked ?b2)))
    :effect (and (handempty ?c) (clear ?b1) (not (clear ?b2)) (on ?b1 ?b2) (not (holding ?c ?b1)))
  )

  (:action unstack-light
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (handempty ?c) (clear ?b1) (on ?b1 ?b2) (not (heavy ?b1)))
    :effect (and (not (handempty ?c)) (not (clear ?b1)) (clear ?b2) (not (on ?b1 ?b2)) (holding ?c ?b1))
  )

  (:action unstack-heavy
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (handempty ?c) (clear ?b1) (on ?b1 ?b2) (heavy ?b1) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (not (clear ?b1)) (clear ?b2) (not (on ?b1 ?b2)) (holding ?c ?b1))
  )
)
